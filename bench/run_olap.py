#!/usr/bin/env python3
"""
OLAP & Query Plan Benchmark Runner for AlloyDB for PostgreSQL vs Cloud SQL for PostgreSQL.

Captures:
- Execution latency across 1 warmup + N measured iterations (median, mean, min, p95)
- Full EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) and human-readable EXPLAIN plans
- On AlloyDB: EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE) plans + columnar engine stats
- Buffer hit/read metrics and table sizes
"""

import argparse
import json
import os
import statistics
import time
from pathlib import Path
import psycopg2

QUERIES = {
    "Q1_full_scan_agg": {
        "name": "Full-table scan & multi-metric aggregation (TPC-H Q1 style)",
        "sql": """
            SELECT
                return_flag,
                line_status,
                ship_mode,
                SUM(quantity) AS sum_qty,
                SUM(extended_price) AS sum_base_price,
                SUM(extended_price * (1 - discount)) AS sum_disc_price,
                SUM(extended_price * (1 - discount) * (1 + tax)) AS sum_charge,
                AVG(quantity) AS avg_qty,
                AVG(discount) AS avg_disc,
                COUNT(*) AS count_order
            FROM order_lineitems
            WHERE ship_date <= DATE '2025-09-30'
            GROUP BY return_flag, line_status, ship_mode
            ORDER BY return_flag, line_status, ship_mode;
        """,
    },
    "Q2_date_range_agg": {
        "name": "Selective 6-month range filter + revenue roll-up",
        "sql": """
            SELECT
                date_trunc('month', ship_date) AS ship_month,
                ship_mode,
                COUNT(*) AS line_cnt,
                SUM(extended_price * (1 - discount)) AS net_revenue,
                AVG(extended_price) AS avg_price
            FROM order_lineitems
            WHERE ship_date >= DATE '2024-07-01'
              AND ship_date <  DATE '2025-01-01'
              AND discount BETWEEN 0.02 AND 0.08
              AND quantity >= 20
            GROUP BY 1, 2
            ORDER BY 1, 2;
        """,
    },
    "Q3_star_join_3way": {
        "name": "3-way star-schema join (10M lineitems x 2M orders x 200K customers)",
        "sql": """
            SELECT
                c.region,
                c.segment,
                o.channel,
                COUNT(*) AS line_cnt,
                SUM(l.extended_price * (1 - l.discount)) AS net_revenue
            FROM order_lineitems l
            JOIN orders o ON l.order_id = o.order_id
            JOIN customers c ON o.customer_id = c.customer_id
            WHERE l.ship_date >= DATE '2024-01-01'
              AND l.ship_date <  DATE '2025-01-01'
              AND o.order_status = 'F'
            GROUP BY c.region, c.segment, o.channel
            ORDER BY net_revenue DESC
            LIMIT 25;
        """,
    },
    "Q4_wide_narrow_proj": {
        "name": "Wide-table narrow projection (3 of 16 columns touched)",
        "sql": """
            SELECT
                line_status,
                COUNT(*) AS rows_cnt,
                SUM(quantity) AS total_qty,
                SUM(extended_price) AS gross_rev
            FROM order_lineitems
            WHERE quantity > 25
            GROUP BY line_status
            ORDER BY line_status;
        """,
    },
    "Q5_point_lookup": {
        "name": "High-selectivity B-tree index point lookup (control query)",
        "sql": """
            SELECT
                l.lineitem_id,
                l.order_id,
                l.product_id,
                l.quantity,
                l.extended_price,
                o.order_date,
                c.region
            FROM order_lineitems l
            JOIN orders o ON l.order_id = o.order_id
            JOIN customers c ON o.customer_id = c.customer_id
            WHERE l.order_id = 1234567;
        """,
    },
}


def run_benchmark(args):
    conn = psycopg2.connect(
        host=args.host,
        port=args.port,
        dbname=args.dbname,
        user=args.user,
        password=args.password,
        sslmode=args.sslmode,
    )
    conn.autocommit = True
    cur = conn.cursor()

    # Collect environment metadata
    cur.execute("SELECT version();")
    pg_version = cur.fetchone()[0]

    settings_to_read = [
        "shared_buffers",
        "work_mem",
        "max_parallel_workers",
        "max_parallel_workers_per_gather",
        "effective_cache_size",
        "max_wal_size",
        "full_page_writes",
        "checkpoint_timeout",
    ]
    pg_settings = {}
    for s in settings_to_read:
        cur.execute("SHOW " + s + ";")
        pg_settings[s] = cur.fetchone()[0]

    # Configure columnar engine mode on AlloyDB (user-level GUC)
    if args.mode == "alloydb_row":
        cur.execute("SET google_columnar_engine.enable_columnar_scan = off;")
    elif args.mode == "alloydb_columnar":
        cur.execute("SET google_columnar_engine.enable_columnar_scan = on;")

    # Collect relation sizes
    cur.execute("""
        SELECT relname,
               pg_size_pretty(pg_relation_size(relid)) AS heap_size,
               pg_relation_size(relid) AS heap_bytes,
               pg_total_relation_size(relid) AS total_bytes,
               n_live_tup
        FROM pg_stat_user_tables
        WHERE relname IN ('order_lineitems', 'orders', 'customers', 'products')
        ORDER BY total_bytes DESC;
    """)
    table_sizes = [
        {
            "table": r[0],
            "heap_pretty": r[1],
            "heap_bytes": r[2],
            "total_bytes": r[3],
            "live_tuples": r[4],
        }
        for r in cur.fetchall()
    ]

    columnar_relations = []
    if args.mode.startswith("alloydb"):
        try:
            cur.execute("""
                SELECT database_name, schema_name, relation_name,
                       status, size, block_count_in_cc, total_block_count, invalid_block_count
                FROM g_columnar_relations
                ORDER BY size DESC;
            """)
            columnar_relations = [
                {
                    "db": r[0],
                    "schema": r[1],
                    "relation": r[2],
                    "status": r[3],
                    "size_bytes": r[4],
                    "block_count_in_cc": r[5],
                    "total_block_count": r[6],
                    "invalid_block_count": r[7],
                }
                for r in cur.fetchall()
            ]
        except Exception as exc:
            columnar_relations = [{"error": str(exc)}]

    out_dir = Path(args.output_dir)
    plans_dir = out_dir / "plans" / args.mode
    plans_dir.mkdir(parents=True, exist_ok=True)

    results = {
        "mode": args.mode,
        "pg_version": pg_version,
        "pg_settings": pg_settings,
        "table_sizes": table_sizes,
        "columnar_relations": columnar_relations,
        "iterations": args.iterations,
        "queries": {},
    }

    for qid, qmeta in QUERIES.items():
        sql = qmeta["sql"].strip().rstrip(";")
        print(f"[{args.mode}] Running {qid} ({args.warmup} warmup + {args.iterations} runs)...", flush=True)

        # Warmup
        for _ in range(args.warmup):
            cur.execute(sql)
            cur.fetchall()

        # Measured runs (client wall clock + server execution time via EXPLAIN)
        wall_ms = []
        exec_ms = []
        plan_ms = []
        last_json_plan = None
        last_rows = None

        for idx in range(args.iterations):
            t0 = time.perf_counter()
            cur.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}")
            plan_json = cur.fetchone()[0]
            t1 = time.perf_counter()

            wall_ms.append((t1 - t0) * 1000.0)
            top = plan_json[0]
            exec_ms.append(float(top.get("Execution Time", 0.0)))
            plan_ms.append(float(top.get("Planning Time", 0.0)))
            last_json_plan = plan_json

        # Capture human-readable EXPLAIN text (with COLUMNAR_ENGINE option on AlloyDB)
        explain_opts = "ANALYZE, BUFFERS, COLUMNAR_ENGINE" if args.mode == "alloydb_columnar" else "ANALYZE, BUFFERS"
        try:
            cur.execute(f"EXPLAIN ({explain_opts}) {sql}")
            text_plan = "\n".join(r[0] for r in cur.fetchall())
        except Exception:
            cur.execute(f"EXPLAIN (ANALYZE, BUFFERS) {sql}")
            text_plan = "\n".join(r[0] for r in cur.fetchall())

        # Capture row count & sample output checksum for correctness verification
        cur.execute(sql)
        rows = cur.fetchall()
        last_rows = len(rows)

        (plans_dir / f"{qid}.txt").write_text(text_plan + "\n", encoding="utf-8")
        (plans_dir / f"{qid}.json").write_text(json.dumps(last_json_plan, indent=2), encoding="utf-8")

        sorted_exec = sorted(exec_ms)
        p95_idx = min(len(sorted_exec) - 1, int(round(0.95 * (len(sorted_exec) - 1))))

        # Extract buffer stats from top-level plan node
        root_plan = last_json_plan[0]["Plan"]
        results["queries"][qid] = {
            "name": qmeta["name"],
            "result_rows": last_rows,
            "exec_ms_runs": [round(x, 3) for x in exec_ms],
            "exec_ms_median": round(statistics.median(exec_ms), 3),
            "exec_ms_mean": round(statistics.mean(exec_ms), 3),
            "exec_ms_min": round(min(exec_ms), 3),
            "exec_ms_p95": round(sorted_exec[p95_idx], 3),
            "plan_ms_median": round(statistics.median(plan_ms), 3),
            "wall_ms_median": round(statistics.median(wall_ms), 3),
            "shared_hit_blocks": root_plan.get("Shared Hit Blocks", 0),
            "shared_read_blocks": root_plan.get("Shared Read Blocks", 0),
            "uses_columnar_scan": "custom scan (columnar scan)" in text_plan.lower(),
            "sample_first_row": [str(x) for x in rows[0]] if rows else [],
        }
        print(
            f"  -> {qid}: median={results['queries'][qid]['exec_ms_median']} ms "
            f"(columnar={results['queries'][qid]['uses_columnar_scan']}, "
            f"shared_hit={results['queries'][qid]['shared_hit_blocks']}, "
            f"shared_read={results['queries'][qid]['shared_read_blocks']})",
            flush=True,
        )

    out_path = out_dir / f"olap_{args.mode}.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved OLAP results to {out_path}", flush=True)
    cur.close()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--dbname", default="benchdb")
    parser.add_argument("--user", default="postgres")
    parser.add_argument("--password", required=True)
    parser.add_argument("--sslmode", default="require")
    parser.add_argument("--mode", required=True, choices=["vanilla_pg16", "cloudsql_pg16", "alloydb_row", "alloydb_columnar"])
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--output-dir", default="results")
    run_benchmark(parser.parse_args())

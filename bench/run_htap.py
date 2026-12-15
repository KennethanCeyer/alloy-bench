#!/usr/bin/env python3
"""
HTAP Concurrent Benchmark: runs pgbench OLTP writes concurrently with OLAP queries
to measure OLTP throughput interference and analytical query latency under load.
"""

import argparse
import json
import re
import statistics
import subprocess
import threading
import time
from pathlib import Path
import psycopg2

OLAP_HTAP_SQL = """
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
"""


def run_olap_loop(args, stop_event, latencies_ms, errors):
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
    if args.mode == "alloydb_columnar":
        cur.execute("SET google_columnar_engine.enable_columnar_scan = on;")
    elif args.mode == "alloydb_row":
        cur.execute("SET google_columnar_engine.enable_columnar_scan = off;")

    while not stop_event.is_set():
        t0 = time.perf_counter()
        try:
            cur.execute(OLAP_HTAP_SQL)
            cur.fetchall()
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        except Exception as exc:
            errors.append(str(exc))
            time.sleep(0.2)
    cur.close()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, default=5432)
    parser.add_argument("--dbname", default="benchdb")
    parser.add_argument("--user", default="postgres")
    parser.add_argument("--password", required=True)
    parser.add_argument("--sslmode", default="require")
    parser.add_argument("--mode", required=True, choices=["vanilla_pg16", "cloudsql_pg16", "alloydb_row", "alloydb_columnar"])
    parser.add_argument("--clients", type=int, default=32)
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--output-dir", default="results")
    args = parser.parse_args()

    env = dict(**__import__("os").environ)
    env["PGPASSWORD"] = args.password
    env["PGSSLMODE"] = args.sslmode

    # Baseline OLTP-only run (30s)
    print(f"[{args.mode}] HTAP Step 1: OLTP-only baseline ({args.clients} clients, 30s)...", flush=True)
    base_cmd = [
        "pgbench", "-h", args.host, "-p", str(args.port), "-U", args.user,
        "-c", str(args.clients), "-j", "8", "-T", "30", "-M", "prepared", args.dbname,
    ]
    base_out = subprocess.check_output(base_cmd, env=env, stderr=subprocess.STDOUT, text=True)

    # Concurrent OLTP + OLAP run
    print(f"[{args.mode}] HTAP Step 2: Concurrent OLTP ({args.clients} clients) + OLAP loop ({args.duration}s)...", flush=True)
    stop_event = threading.Event()
    olap_latencies = []
    olap_errors = []
    t = threading.Thread(target=run_olap_loop, args=(args, stop_event, olap_latencies, olap_errors))
    t.start()

    conc_cmd = [
        "pgbench", "-h", args.host, "-p", str(args.port), "-U", args.user,
        "-c", str(args.clients), "-j", "8", "-T", str(args.duration),
        "-M", "prepared", "-P", "5", args.dbname,
    ]
    conc_out = subprocess.check_output(conc_cmd, env=env, stderr=subprocess.STDOUT, text=True)
    stop_event.set()
    t.join()

    def parse_pgbench(text):
        tps_m = re.search(r"tps\s*=\s*([0-9.]+)", text)
        lat_m = re.search(r"latency average\s*=\s*([0-9.]+)\s*ms", text)
        return {
            "tps": float(tps_m.group(1)) if tps_m else None,
            "latency_avg_ms": float(lat_m.group(1)) if lat_m else None,
        }

    base_stats = parse_pgbench(base_out)
    conc_stats = parse_pgbench(conc_out)
    tps_drop_pct = None
    if base_stats["tps"] and conc_stats["tps"]:
        tps_drop_pct = round((1.0 - conc_stats["tps"] / base_stats["tps"]) * 100.0, 2)

    sorted_olap = sorted(olap_latencies)
    result = {
        "mode": args.mode,
        "oltp_clients": args.clients,
        "duration_sec": args.duration,
        "oltp_only": base_stats,
        "oltp_concurrent": conc_stats,
        "oltp_tps_drop_pct": tps_drop_pct,
        "olap_queries_completed": len(olap_latencies),
        "olap_median_ms": round(statistics.median(olap_latencies), 2) if olap_latencies else None,
        "olap_p95_ms": round(sorted_olap[int(0.95 * (len(sorted_olap) - 1))], 2) if olap_latencies else None,
        "olap_errors": olap_errors,
    }

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"htap_{args.mode}.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved HTAP results to {out_path}: {json.dumps(result)}", flush=True)


if __name__ == "__main__":
    main()

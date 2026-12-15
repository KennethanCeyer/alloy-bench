#!/usr/bin/env bash
set -euo pipefail

# Runs the FAIR 3-way Multi-Zone Sync benchmark suite sequentially from alloy-bench-runner:
#   1. Self-Managed Vanilla PostgreSQL 16 Multi-Zone Sync HA (us-central1-a + sync standby us-central1-b)
#   2. Cloud SQL for PostgreSQL 16 Enterprise Regional HA (db-custom-4-26624, 250 GB Regional PD-SSD)
#   3. AlloyDB for PostgreSQL 16 (4 vCPU / 32 GB, Multi-Zone Colossus Sync, Row + Columnar Engine)

VANILLA_HOST="${VANILLA_HOST:?set VANILLA_HOST}"
CLOUDSQL_HOST="${CLOUDSQL_HOST:?set CLOUDSQL_HOST}"
ALLOYDB_HOST="${ALLOYDB_HOST:?set ALLOYDB_HOST}"
export PGPASSWORD="${BENCH_PASSWORD:?set BENCH_PASSWORD}"
export PGSSLMODE="require"

OUT_DIR="${OUT_DIR:-/tmp/bench_results}"
rm -rf "${OUT_DIR}"
mkdir -p "${OUT_DIR}"

ensure_db() {
  local host="$1"
  psql -h "${host}" -U postgres -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='benchdb'" | grep -q 1 \
    || psql -h "${host}" -U postgres -d postgres -c "CREATE DATABASE benchdb;"
}

echo "=== Verifying Vanilla PG 16 synchronous standby replication ==="
SYNC_STATE=$(psql -h "${VANILLA_HOST}" -U postgres -d postgres -t -A -c "SELECT sync_state FROM pg_stat_replication WHERE application_name = 'pg16_standby' LIMIT 1;")
echo "Vanilla PG 16 sync_state = '${SYNC_STATE}'"
if [[ "${SYNC_STATE}" != "sync" ]]; then
  echo "ERROR: Vanilla PG 16 standby is NOT in sync state! Aborting to prevent asymmetric benchmark."
  exit 1
fi

echo "=== Measuring baseline SQL RTT (500 x SELECT 1) & collecting GUCs ==="
python3 - <<PYEOF
import json, os, statistics, time, psycopg2
targets = {
    "vanilla_pg16": os.environ["VANILLA_HOST"],
    "cloudsql_pg16": os.environ["CLOUDSQL_HOST"],
    "alloydb_pg16": os.environ["ALLOYDB_HOST"],
}
guc_names = [
    "server_version", "shared_buffers", "effective_cache_size", "work_mem",
    "maintenance_work_mem", "max_connections", "max_parallel_workers",
    "max_parallel_workers_per_gather", "max_worker_processes", "max_wal_size",
    "min_wal_size", "checkpoint_timeout", "checkpoint_completion_target",
    "random_page_cost", "full_page_writes", "synchronous_commit",
    "synchronous_standby_names", "wal_compression", "jit"
]
rtts = {}
gucs = {}
for label, host in targets.items():
    conn = psycopg2.connect(host=host, dbname="postgres", user="postgres", password=os.environ["PGPASSWORD"], sslmode="require")
    conn.autocommit = True
    cur = conn.cursor()
    # Warmup
    for _ in range(20):
        cur.execute("SELECT 1;")
        cur.fetchone()
    samples = []
    for _ in range(500):
        t0 = time.perf_counter()
        cur.execute("SELECT 1;")
        cur.fetchone()
        samples.append((time.perf_counter() - t0) * 1000.0)
    samples.sort()
    rtts[label] = {
        "median_ms": round(statistics.median(samples), 3),
        "p95_ms": round(samples[int(0.95 * (len(samples) - 1))], 3),
        "mean_ms": round(statistics.mean(samples), 3),
    }
    cur.execute("SELECT name, setting || COALESCE(' ' || unit, '') FROM pg_settings WHERE name = ANY(%s) ORDER BY name;", (guc_names,))
    gucs[label] = {r[0]: r[1] for r in cur.fetchall()}
    if label == "alloydb_pg16":
        cur.execute("SELECT name, setting || COALESCE(' ' || unit, '') FROM pg_settings WHERE name LIKE 'google_columnar_engine.%' ORDER BY name;")
        for r in cur.fetchall():
            gucs[label][r[0]] = r[1]
    cur.close()
    conn.close()

out = "${OUT_DIR}"
with open(f"{out}/network_rtt.json", "w") as f:
    json.dump(rtts, f, indent=2)
with open(f"{out}/gucs_all.json", "w") as f:
    json.dump(gucs, f, indent=2)
print("RTT:", json.dumps(rtts))
PYEOF

run_target() {
  local label="$1"
  local host="$2"
  local mode_olap="$3"

  echo "================================================================"
  echo "STARTING TARGET: ${label} (${host})"
  echo "================================================================"
  ensure_db "${host}"

  # 1. OLTP scaling (scale=200, T=30s per concurrency, plus 150s sustained write stress)
  bash bench/run_oltp.sh "${label}" "${host}" benchdb "${OUT_DIR}" 200 30

  # 2. Load 12.25M-row OLAP star schema and record wall-clock load time
  echo "=== [${label}] Loading 12.25M-row OLAP star schema ==="
  local t0 t1 elapsed
  t0=$(date +%s.%N)
  psql -h "${host}" -U postgres -d benchdb -v ON_ERROR_STOP=1 -f sql/schema_olap.sql > "${OUT_DIR}/olap_load_${label}.log" 2>&1
  t1=$(date +%s.%N)
  elapsed=$(python3 -c "print(round(${t1} - ${t0}, 2))")
  echo "${label} ${elapsed}" >> "${OUT_DIR}/olap_load_times.txt"
  echo "=== [${label}] OLAP schema load finished in ${elapsed}s ==="

  # 3. OLAP queries & plans
  if [[ "${label}" == "alloydb_pg16" ]]; then
    echo "=== [alloydb_pg16] Populating Columnar Engine ==="
    psql -h "${host}" -U postgres -d benchdb -v ON_ERROR_STOP=1 -f sql/populate_columnar.sql \
      > "${OUT_DIR}/columnar_populate.log" 2>&1
    psql -h "${host}" -U postgres -d benchdb -c "SELECT relation_name, count(*) AS unit_count, sum(size) AS total_bytes, sum(invalidation_block_count) AS invalid_blocks FROM g_columnar_units GROUP BY relation_name ORDER BY total_bytes DESC;" \
      > "${OUT_DIR}/columnar_units_summary.txt" 2>&1 || true

    python3 bench/run_olap.py --host "${host}" --password "${PGPASSWORD}" --mode alloydb_row --warmup 1 --iterations 5 --output-dir "${OUT_DIR}"
    python3 bench/run_olap.py --host "${host}" --password "${PGPASSWORD}" --mode alloydb_columnar --warmup 1 --iterations 5 --output-dir "${OUT_DIR}"
    python3 bench/run_htap.py --host "${host}" --password "${PGPASSWORD}" --mode alloydb_columnar --clients 32 --duration 45 --output-dir "${OUT_DIR}"
  else
    python3 bench/run_olap.py --host "${host}" --password "${PGPASSWORD}" --mode "${mode_olap}" --warmup 1 --iterations 5 --output-dir "${OUT_DIR}"
    python3 bench/run_htap.py --host "${host}" --password "${PGPASSWORD}" --mode "${mode_olap}" --clients 32 --duration 45 --output-dir "${OUT_DIR}"
  fi
}

run_target "vanilla_pg16" "${VANILLA_HOST}" "vanilla_pg16"
run_target "cloudsql_pg16" "${CLOUDSQL_HOST}" "cloudsql_pg16"
run_target "alloydb_pg16" "${ALLOYDB_HOST}" "alloydb_columnar"

# Bonus side-check: measure standalone (no sync replica) TPS on Vanilla PG primary for explicit transparency
echo "=== [vanilla_pg16] Side-check: Standalone (no sync replica) c=64 RW TPS ==="
psql -h "${VANILLA_HOST}" -U postgres -d benchdb -c "ALTER SYSTEM SET synchronous_standby_names = '';" -c "SELECT pg_reload_conf();"
sleep 2
pgbench -h "${VANILLA_HOST}" -U postgres -c 64 -j 8 -T 30 -M prepared -P 5 -r benchdb \
  2>&1 | tee "${OUT_DIR}/oltp/vanilla_pg16/rw_c64_standalone_ref.log"
psql -h "${VANILLA_HOST}" -U postgres -d benchdb -c "ALTER SYSTEM SET synchronous_standby_names = 'FIRST 1 (pg16_standby)';" -c "SELECT pg_reload_conf();"

python3 bench/parse_oltp.py --results-dir "${OUT_DIR}"
python3 -c '
import json, pathlib
out = pathlib.Path("'"${OUT_DIR}"'")
times = {}
for line in (out / "olap_load_times.txt").read_text().splitlines():
    parts = line.strip().split()
    if len(parts) == 2:
        times[parts[0]] = float(parts[1])
(out / "olap_load_times.json").write_text(json.dumps(times, indent=2), encoding="utf-8")
print("OLAP load times:", times)
'
echo "ALL FAIR 3-WAY MULTI-ZONE SYNC BENCHMARKS COMPLETE!"

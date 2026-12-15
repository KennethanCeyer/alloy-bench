#!/usr/bin/env bash
set -euo pipefail

# Runs the complete 3-way benchmark suite sequentially from alloy-bench-runner:
#   1. Self-Managed Vanilla PostgreSQL 16 (n2-highmem-4, 4 vCPU / 32 GB, 250 GB PD-SSD)
#   2. Cloud SQL for PostgreSQL 16 Enterprise (db-custom-4-26624, 4 vCPU / 26 GB, 250 GB PD-SSD)
#   3. AlloyDB for PostgreSQL 16 (4 vCPU / 32 GB, Row mode + Columnar Engine mode)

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
echo "ALL 3-WAY BENCHMARKS COMPLETE!"

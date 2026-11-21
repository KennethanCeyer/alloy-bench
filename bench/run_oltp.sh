#!/usr/bin/env bash
set -euo pipefail

# Standardized pgbench OLTP benchmark suite for AlloyDB vs Cloud SQL (PostgreSQL 16)
# Usage:
#   PGPASSWORD=... ./run_oltp.sh <label> <host> <dbname> <output_dir> [scale] [duration]

LABEL="${1:?label required (e.g., cloudsql_pg16 or alloydb_pg16)}"
HOST="${2:?host required}"
DBNAME="${3:-benchdb}"
OUT_DIR="${4:-results}"
SCALE="${5:-200}"
DURATION="${6:-60}"
PGUSER="${PGUSER:-postgres}"
export PGSSLMODE="${PGSSLMODE:-require}"

mkdir -p "${OUT_DIR}/oltp/${LABEL}"

echo "=== [${LABEL}] Initializing pgbench schema (scale=${SCALE}, ~$(echo "${SCALE} * 15" | bc) MB) ==="
pgbench -h "${HOST}" -U "${PGUSER}" -i -s "${SCALE}" --init-steps=dtgvp "${DBNAME}" \
  2>&1 | tee "${OUT_DIR}/oltp/${LABEL}/init.log"

echo "=== [${LABEL}] Warmup (20s, 16 clients) ==="
pgbench -h "${HOST}" -U "${PGUSER}" -c 16 -j 8 -T 20 -M prepared "${DBNAME}" \
  > "${OUT_DIR}/oltp/${LABEL}/warmup.log" 2>&1

# 1. Read-Write TPC-B-like scaling across 16, 32, 64, 128 clients
for CLIENTS in 16 32 64 128; do
  JOBS=$(( CLIENTS < 8 ? CLIENTS : 8 ))
  echo "=== [${LABEL}] OLTP Read-Write: c=${CLIENTS}, j=${JOBS}, T=${DURATION}s ==="
  pgbench -h "${HOST}" -U "${PGUSER}" \
    -c "${CLIENTS}" -j "${JOBS}" -T "${DURATION}" \
    -M prepared -P 5 -r "${DBNAME}" \
    2>&1 | tee "${OUT_DIR}/oltp/${LABEL}/rw_c${CLIENTS}.log"
done

# 2. Read-Only scaling across 16, 32, 64, 128 clients
for CLIENTS in 16 32 64 128; do
  JOBS=$(( CLIENTS < 8 ? CLIENTS : 8 ))
  echo "=== [${LABEL}] OLTP Read-Only: c=${CLIENTS}, j=${JOBS}, T=${DURATION}s ==="
  pgbench -h "${HOST}" -U "${PGUSER}" \
    -S -c "${CLIENTS}" -j "${JOBS}" -T "${DURATION}" \
    -M prepared -P 5 -r "${DBNAME}" \
    2>&1 | tee "${OUT_DIR}/oltp/${LABEL}/ro_c${CLIENTS}.log"
done

# 3. Sustained Write-Heavy WAL Stress (150s with 1-second progress intervals)
# Captures checkpoint-induced throughput jitter on standard PG vs AlloyDB Log Processing Service
cat > /tmp/write_stress.sql <<'EOF'
\set aid random(1, 100000 * :scale)
\set bid random(1, 1 * :scale)
\set tid random(1, 10 * :scale)
\set delta random(-5000, 5000)
BEGIN;
UPDATE pgbench_accounts SET abalance = abalance + :delta WHERE aid = :aid;
INSERT INTO pgbench_history (tid, bid, aid, delta, mtime) VALUES (:tid, :bid, :aid, :delta, CURRENT_TIMESTAMP);
END;
EOF

echo "=== [${LABEL}] Sustained Write-Heavy WAL Stress (c=64, j=8, T=150s, 1s progress) ==="
pgbench -h "${HOST}" -U "${PGUSER}" \
  -f /tmp/write_stress.sql -D scale="${SCALE}" \
  -c 64 -j 8 -T 150 -M prepared -P 1 -r "${DBNAME}" \
  2>&1 | tee "${OUT_DIR}/oltp/${LABEL}/write_stress_150s.log"

echo "=== [${LABEL}] OLTP benchmark suite complete ==="

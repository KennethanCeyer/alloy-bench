# alloy-bench

Reproducible Google Cloud benchmark suite comparing **AlloyDB for PostgreSQL 16** (row-oriented and built-in columnar engine) against **Cloud SQL for PostgreSQL 16** (Enterprise, PD-SSD) on matched 4 vCPU compute in `us-central1`.

## Benchmark Environment

| Component | Specification |
| :--- | :--- |
| Region / VPC | `us-central1` / Private Service Access (`default` VPC) |
| AlloyDB for PostgreSQL | PostgreSQL 16.14, Zonal Primary, 4 vCPU / 32 GB RAM (`shared_buffers = 17490 MB`, `google_columnar_engine.memory_size_in_mb = 8192`) |
| Cloud SQL for PostgreSQL | PostgreSQL 16.15, Enterprise Zonal, `db-custom-4-26624` (4 vCPU / 26 GB RAM, `shared_buffers = 8684 MB`), 250 GB PD-SSD |
| Benchmark Runner | Compute Engine `n2-standard-8` (8 vCPU / 32 GB RAM, Ubuntu 24.04, `pgbench` 16.15, `psycopg2` 2.9.9) |

Note on memory parity: Cloud SQL Enterprise caps memory at 6.5 GiB/vCPU (26 GB on 4 vCPU), whereas AlloyDB allocates 8 GiB/vCPU (32 GB). With 8 GB allocated to the columnar engine, AlloyDB leaves 24 GB for row-store buffers and OS cache, comparable to Cloud SQL's 26 GB.

## Observed Results Summary

### Bulk Ingestion & Schema Build (12.25M rows + 5 indexes + VACUUM ANALYZE)

| Target | Elapsed Time |
| :--- | :--- |
| Cloud SQL for PostgreSQL 16 (250 GB PD-SSD) | 116.9 s |
| AlloyDB for PostgreSQL 16 | 69.7 s (1.68x faster) |

### OLTP Scaling (`pgbench` scale 200, 30s steady-state runs)

| Workload | Clients | Cloud SQL TPS (Avg Latency) | AlloyDB TPS (Avg Latency) | Ratio (AlloyDB / Cloud SQL) |
| :--- | :---: | :---: | :---: | :---: |
| Read-Write | 16 | 2,857.0 (5.60 ms) | 2,020.0 (7.92 ms) | 0.71x |
| Read-Write | 32 | 3,695.7 (8.65 ms) | 3,620.0 (8.83 ms) | 0.98x |
| Read-Write | 64 | 3,596.2 (17.77 ms) | 4,725.5 (13.52 ms) | 1.31x |
| Read-Write | 128 | 3,350.1 (38.10 ms) | 5,144.3 (24.77 ms) | 1.54x |
| Read-Only | 16 | 27,308.3 (0.59 ms) | 17,660.8 (0.91 ms) | 0.65x |
| Read-Only | 32 | 37,111.2 (0.86 ms) | 32,233.4 (0.99 ms) | 0.87x |
| Read-Only | 64 | 33,571.2 (1.90 ms) | 49,780.8 (1.28 ms) | 1.48x |
| Read-Only | 128 | 27,181.0 (4.70 ms) | 54,723.4 (2.33 ms) | 2.01x |
| Sustained Write Stress (150s) | 64 | 6,943.3 (9.21 ms) | 11,330.0 (5.65 ms) | 1.63x |

### OLAP Queries (10M `order_lineitems` wide fact table, median of 5 runs)

| Query | Cloud SQL PG 16 (Row) | AlloyDB (Columnar OFF) | AlloyDB (Columnar ON) | Shared Buffer Hits (Cloud SQL -> Columnar) |
| :--- | :---: | :---: | :---: | :---: |
| Q1: Full-scan multi-metric (`NUMERIC`) | 8,031.9 ms | 5,433.2 ms | 6,176.4 ms | 285,609 -> 30 |
| Q2: 6-month selective filter roll-up | 1,364.6 ms | 806.7 ms | 307.7 ms (4.43x) | 285,611 -> 0 |
| Q3: 3-way star join (10M x 2M x 200K) | 2,954.2 ms | 1,684.8 ms | 995.1 ms (2.97x) | 326,024 -> 4,103 |
| Q4: Wide-table 3-column projection | 1,634.6 ms | 1,051.3 ms | 1,022.3 ms (1.60x) | 285,593 -> 14 |
| Q5: B-tree index point lookup (control) | 0.067 ms | 0.030 ms | 0.031 ms | 12 -> 12 |

With `SET google_columnar_engine.enable_vectorized_join = on;`, Q3 dropped further to 892.5 ms (3.31x vs Cloud SQL, `shared hit = 3`).

### Concurrent HTAP (32 OLTP write clients + continuous OLAP loop, 45s)

| Target | OLTP Only | OLTP + OLAP | OLTP Drop | OLAP Median Latency | OLAP Queries Completed |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Cloud SQL PG 16 | 4,108.1 TPS | 3,154.8 TPS | -23.21% | 11,922.6 ms | 4 |
| AlloyDB Columnar | 3,905.7 TPS | 3,076.6 TPS | -21.23% | 5,435.9 ms (2.19x) | 9 |

## Repository Layout

```text
alloy-bench/
├── scripts/
│   ├── 01_provision.sh        # Provision PSA, AlloyDB, Cloud SQL, and GCE runner VM
│   ├── 02_teardown.sh         # Tear down all GCP resources to stop billing
│   ├── generate_diagrams.py   # Architecture and execution-path SVG diagrams
│   └── plot_benchmarks.py     # Generate monotone SVG benchmark charts from JSON outputs
├── sql/
│   ├── schema_olap.sql        # 12.25M-row HTAP/OLAP star schema (10M wide lineitems)
│   └── populate_columnar.sql  # Populate AlloyDB Columnar Engine explicitly
├── bench/
│   ├── run_oltp.sh            # pgbench scale 200 (RW, RO, 150s sustained write stress)
│   ├── run_olap.py            # Q1-Q5 latency + EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE)
│   ├── run_htap.py            # Concurrent OLTP (32 clients) + OLAP loop interference test
│   └── parse_oltp.py          # Parse pgbench summary and 1-second TPS time series
├── results/                   # Raw JSON metrics, pgbench logs, and EXPLAIN plans
└── assets/                    # Generated architecture diagrams and benchmark SVG charts
```

## Reproducing

```bash
export GCP_PROJECT="your-gcp-project"
export GCP_REGION="us-central1"
export GCP_ZONE="us-central1-a"
export BENCH_PASSWORD="strong-random-password"

./scripts/01_provision.sh
# Run OLAP, OLTP, and HTAP scripts from alloy-bench-runner
# Always tear down resources when finished:
./scripts/02_teardown.sh
```

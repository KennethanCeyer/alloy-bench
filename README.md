<h1 align="center">AlloyDB for PostgreSQL Benchmark Suite</h1>
<p align="center">
  <img width="110" src="./assets/alloydb-logo.svg" alt="AlloyDB for PostgreSQL" />
</p>

<p align="center">
  <b>Reproducible GCP Benchmark: AlloyDB for PostgreSQL 16 vs Cloud SQL for PostgreSQL 16</b><br/>
  OLTP Concurrency Scaling + 150s Sustained Write Stress + 10M-Row OLAP Query Plans + Concurrent HTAP
</p>

---

This repository contains the provisioning scripts, workloads, raw `pgbench` logs, and `EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE)` plans used to evaluate **AlloyDB for PostgreSQL 16** (row mode and built-in columnar engine) against **Cloud SQL for PostgreSQL 16** (Enterprise, PD-SSD) on matched 4 vCPU hardware in GCP `us-central1`.

---

## Testbed Architecture

All targets run inside the same `us-central1` VPC (`default`) over Private Service Access. A dedicated `n2-standard-8` (8 vCPU / 32 GB RAM) Compute Engine VM runs every timed workload sequentially against 1 database at a time to avoid client-side contention.

```mermaid
flowchart LR
    Client["Compute Engine Runner\nn2-standard-8 (8 vCPU / 32 GB)\npgbench 16.15 + psycopg2"]

    subgraph VPC["GCP us-central1 · default VPC (Private Service Access)"]
        Alloy["AlloyDB for PostgreSQL 16.14\n4 vCPU / 32 GB RAM\nshared_buffers 17.1 GB + Columnar 8 GB\nColossus + Log Processing Service"]
        CSQL["Cloud SQL for PostgreSQL 16.15\ndb-custom-4-26624 (4 vCPU / 26 GB)\nshared_buffers 8.5 GB\n250 GB PD-SSD"]
    end

    Client -- "SSL Private IP" --> Alloy
    Client -- "SSL Private IP" --> CSQL
```

> Memory parity note: Cloud SQL Enterprise caps RAM at 6.5 GiB/vCPU (26 GB on 4 vCPU). Reserving 8 GB of AlloyDB's 32 GB for `google_columnar_engine` leaves 24 GB for row buffers and OS cache, keeping both the `pgbench` scale 200 dataset (about 3 GB) and the OLAP schema (about 2.5 GB) fully RAM-resident on both engines.

---

## Measured Results

### OLTP Scaling (`pgbench` scale 200, 30s steady-state runs)

<p align="center">
  <img src="./assets/oltp-scaling-en.svg" width="780" alt="OLTP Concurrency Scaling" />
  <br/>
  <i><b>OLTP Concurrency Scaling:</b> Cloud SQL leads at 16 clients due to local-zone PD-SSD commit RTT, while AlloyDB scales past 32 clients to reach 1.54x Read-Write (5,144 TPS) and 2.01x Read-Only (54,723 TPS) at 128 clients.</i>
</p>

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

---

### Sustained Write Stress (150s, 64 clients, 1s sampling)

<p align="center">
  <img src="./assets/write-stability-en.svg" width="780" alt="150s Sustained Write Stability" />
  <br/>
  <i><b>Sustained Write Stability:</b> Offloading 8 KB full-page writes and checkpoint dirty-buffer flushes to the Log Processing Service lets AlloyDB sustain 11,330 TPS (5.65 ms avg latency, 1.63x vs Cloud SQL's 6,943 TPS).</i>
</p>

Bulk loading 12.25M rows (10M `order_lineitems`, 2M `orders`, 200K `customers`, 50K `products`), building 5 indexes, and running `VACUUM ANALYZE` took **69.7 seconds** on AlloyDB versus **116.9 seconds** on Cloud SQL (1.68x faster).

---

### OLAP Queries & Execution Plans (10M-Row Fact Table)

<p align="center">
  <img src="./assets/olap-latency-en.svg" width="780" alt="OLAP Query Latency Comparison" />
  <br/>
  <i><b>Analytical Query Latency (median of 5 runs):</b> Columnar SIMD filtering (Q2, 4.43x, 0 buffer hits) and Bloom filter pushdown (Q3, 2.97x; 3.31x with Vectorized Hash Join) accelerate selective analytics, while Q1 exposes tuple-materialization overhead on low-selectivity NUMERIC scans.</i>
</p>

| Query | Cloud SQL PG 16 | AlloyDB (Row) | AlloyDB (Columnar) | Shared Buffer Hits (Cloud SQL -> Columnar) |
| :--- | :---: | :---: | :---: | :---: |
| Q1: Full-scan `NUMERIC` multi-agg | 8,031.9 ms | 5,433.2 ms | 6,176.4 ms | 285,609 -> 30 |
| Q2: 6-month selective filter | 1,364.6 ms | 806.7 ms | 307.7 ms (4.43x) | 285,611 -> 0 |
| Q3: 3-way star join (10M x 2M x 200K) | 2,954.2 ms | 1,684.8 ms | 995.1 ms (2.97x) | 326,024 -> 4,103 |
| Q4: Wide-table 3-column projection | 1,634.6 ms | 1,051.3 ms | 1,022.3 ms (1.60x) | 285,593 -> 14 |
| Q5: B-tree point lookup (control) | 0.067 ms | 0.030 ms | 0.031 ms | 12 -> 12 |

---

### Concurrent HTAP Contention (32 OLTP Writers + Continuous OLAP Loop, 45s)

<p align="center">
  <img src="./assets/htap-impact-en.svg" width="780" alt="HTAP Interference Comparison" />
  <br/>
  <i><b>HTAP Interference:</b> On a single 4 vCPU primary, both engines see a 21-23% OLTP drop from CPU sharing, while AlloyDB Columnar cuts concurrent analytical latency by 2.19x (5,436 ms vs 11,923 ms) and avoids evicting hot OLTP heap pages.</i>
</p>

---

## Repository Structure

```text
alloy-bench/
├── README.md
├── scripts/
│   ├── 01_provision.sh        # Provision PSA, AlloyDB, Cloud SQL, and GCE runner VM
│   ├── 02_teardown.sh         # Delete all GCP benchmark resources immediately
│   ├── generate_diagrams.py   # Architecture and write/columnar path SVG generators
│   └── plot_benchmarks.py     # Generate monotone SVG charts from JSON benchmark outputs
├── sql/
│   ├── schema_olap.sql        # 12.25M-row HTAP/OLAP star schema (10M wide lineitems)
│   └── populate_columnar.sql  # Populate AlloyDB columnar units and inspect g_columnar_relations
├── bench/
│   ├── run_oltp.sh            # pgbench scale 200 (RW, RO, 150s sustained write stress)
│   ├── run_olap.py            # Q1-Q5 latency + EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE)
│   ├── run_htap.py            # Concurrent OLTP (32 clients) + OLAP aggregation loop
│   └── parse_oltp.py          # Parse pgbench summaries and 1-second TPS time series
├── results/                   # Raw JSON outputs, pgbench logs, and EXPLAIN plans
└── assets/                    # Official AlloyDB logo and generated SVG charts
```

---

## Quick Start

```bash
export GCP_PROJECT="your-gcp-project"
export GCP_REGION="us-central1"
export GCP_ZONE="us-central1-a"
export BENCH_PASSWORD="strong-random-password"

# 1. Provision AlloyDB, Cloud SQL, and Compute Engine runner VM
./scripts/01_provision.sh

# 2. Run OLAP, OLTP, and HTAP benchmarks from alloy-bench-runner
#    (see bench/run_olap.py, bench/run_oltp.sh, bench/run_htap.py)

# 3. Always delete all resources after collecting results
./scripts/02_teardown.sh
```

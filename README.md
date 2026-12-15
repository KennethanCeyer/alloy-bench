<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="440" alt="alloy-bench logo" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="440" alt="alloy-bench logo" />
</p>

<p align="center">
  Reproducible GCP benchmark suite comparing AlloyDB for PostgreSQL 16 against Cloud SQL for PostgreSQL 16 across OLTP, sustained writes, OLAP query plans, and concurrent HTAP workloads.
</p>

`alloy-bench` packages the provisioning scripts, SQL schemas, workload runners, raw `pgbench` logs, and `EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE)` plans needed to evaluate AlloyDB for PostgreSQL against standard PostgreSQL on matched 4 vCPU GCP hardware. You can inspect every recorded run directly under `results/` without spending cloud credits, or launch an identical testbed in your own GCP project and tear it down when finished.

Companion architectural deep-dive articles: [English](https://blog.sungmin.me/en/posts/alloydb-for-postgresql-architecture-and-benchmark) and [Korean](https://blog.sungmin.me/ko/posts/alloydb-for-postgresql-architecture-and-benchmark).

## Quick Start

If you want to review the measured numbers and execution plans right away, clone the repository and inspect the saved artifacts under `results/`:

```bash
git clone https://github.com/KennethanCeyer/alloy-bench.git
cd alloy-bench
cat results/plans/alloydb_columnar/Q3_star_join_3way.txt
```

To reproduce the full benchmark on Google Cloud, export your project settings and run the provisioning script. The script enables the required APIs, configures Private Service Access on the `default` VPC, and creates the AlloyDB instance, the Cloud SQL instance, and an `n2-standard-8` runner VM in `us-central1`:

```bash
export GCP_PROJECT="your-gcp-project"
export GCP_REGION="us-central1"
export GCP_ZONE="us-central1-a"
export BENCH_PASSWORD="strong-random-password"

# 1. Provision AlloyDB, Cloud SQL, and the Compute Engine runner VM
./scripts/01_provision.sh

# 2. SSH into alloy-bench-runner and run OLTP, OLAP, and HTAP workloads
#    bench/run_oltp.sh, bench/run_olap.py, bench/run_htap.py

# 3. Delete all cloud resources as soon as collection finishes
./scripts/02_teardown.sh
```

Always run `./scripts/02_teardown.sh` after collecting results so AlloyDB, Cloud SQL, and Compute Engine billing stops immediately.

## Testbed Architecture

Both database targets run in `us-central1` on the same VPC over Private Service Access, and a dedicated `n2-standard-8` (8 vCPU, 32 GB RAM) runner executes every timed workload against one database at a time to eliminate client-side contention.

<p align="center">
  <img src="./docs/assets/alloydb-architecture_dark.svg#gh-dark-mode-only" width="760" alt="AlloyDB compute and storage architecture" />
  <img src="./docs/assets/alloydb-architecture_light.svg#gh-light-mode-only" width="760" alt="AlloyDB compute and storage architecture" />
</p>

| Component | Configuration | Memory and Storage |
| :--- | :--- | :--- |
| Runner VM | `n2-standard-8` (Ubuntu 24.04) | 8 vCPU, 32 GB RAM, `pgbench` 16 and `psycopg2` |
| AlloyDB for PostgreSQL 16.14 | 4 vCPU, Zonal primary | 32 GB RAM (`shared_buffers` 17.1 GB, Columnar 8 GB), Colossus + LPS |
| Cloud SQL for PostgreSQL 16.15 | `db-custom-4-26624`, Enterprise, Zonal | 26 GB RAM (`shared_buffers` 8.5 GB), 250 GB PD-SSD |

Cloud SQL Enterprise caps memory at 6.5 GiB per vCPU (26 GB on 4 vCPU). Reserving 8 GB of AlloyDB's 32 GB for `google_columnar_engine` leaves 24 GB for row buffers and OS cache, keeping both the `pgbench` scale 200 dataset (about 3 GB) and the 12.25M-row OLAP schema (about 2.5 GB) resident in RAM on both systems. With the testbed aligned, the sections below walk through the four benchmark suites in order: OLTP concurrency scaling, sustained write stress, OLAP analytical plans, and concurrent HTAP contention.

## Measured Results

### OLTP Concurrency Scaling

Each run uses `pgbench` scale 200 with prepared statements (`-M prepared`) for 30 seconds after a 20-second warmup across 16, 32, 64, and 128 concurrent clients.

<p align="center">
  <img src="./docs/assets/oltp-scaling_dark.svg#gh-dark-mode-only" width="760" alt="OLTP concurrency scaling chart" />
  <img src="./docs/assets/oltp-scaling_light.svg#gh-light-mode-only" width="760" alt="OLTP concurrency scaling chart" />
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

At 16 clients, Cloud SQL leads because local-zone network and commit round-trip time dominates per-transaction latency. Above 32 clients, Cloud SQL throughput plateaus and then declines under lock and buffer contention, whereas AlloyDB scales to 1.54x Read-Write throughput (5,144 TPS) and 2.01x Read-Only throughput (54,723 TPS) at 128 clients. To isolate write durability and checkpoint pressure from mixed transactions, the next test runs a write-heavy workload for 150 seconds.

### Sustained Write Stability

Standard PostgreSQL writes full 8 KB pages after checkpoints and flushes dirty buffers directly to attached block storage. AlloyDB streams WAL deltas to the distributed Log Processing Service, which builds 8 KB data pages asynchronously on regional Colossus storage.

<p align="center">
  <img src="./docs/assets/write-path-comparison_dark.svg#gh-dark-mode-only" width="760" alt="Write path comparison between Cloud SQL and AlloyDB" />
  <img src="./docs/assets/write-path-comparison_light.svg#gh-light-mode-only" width="760" alt="Write path comparison between Cloud SQL and AlloyDB" />
</p>

Under 64 concurrent writers for 150 seconds with 1-second sampling (`bench/run_oltp.sh`), AlloyDB sustains 11,330 TPS (5.65 ms average latency, 1,694,706 transactions) compared to 6,943 TPS (9.21 ms average latency, 1,039,014 transactions) on Cloud SQL, a 1.63x throughput gain.

<p align="center">
  <img src="./docs/assets/write-stability_dark.svg#gh-dark-mode-only" width="760" alt="150-second sustained write throughput chart" />
  <img src="./docs/assets/write-stability_light.svg#gh-light-mode-only" width="760" alt="150-second sustained write throughput chart" />
</p>

The same write-path advantage appears during bulk initialization: initializing the `pgbench` scale 200 dataset (20M accounts, primary keys, and vacuum) finished in 25.30 seconds on AlloyDB versus 41.59 seconds on Cloud SQL (1.64x faster). Having measured transactional and write-heavy workloads, the next suite tests analytical queries over a wide star schema.

### OLAP Queries and Columnar Engine Plans

The OLAP suite (`sql/schema_olap.sql` and `bench/run_olap.py`) loads 12.25M rows across `customers` (200K), `products` (50K), `orders` (2M), and a 16-column `order_lineitems` fact table (10M rows, 2,231 MB heap). AlloyDB's columnar engine compresses the populated columns of `order_lineitems` into 164.2 MB in memory and hooks into PostgreSQL's cost-based planner to choose between row and columnar scans per query.

<p align="center">
  <img src="./docs/assets/columnar-engine-flow_dark.svg#gh-dark-mode-only" width="760" alt="AlloyDB columnar engine query execution flow" />
  <img src="./docs/assets/columnar-engine-flow_light.svg#gh-light-mode-only" width="760" alt="AlloyDB columnar engine query execution flow" />
</p>

Every query runs 1 warmup pass followed by 5 measured executions using `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`.

<p align="center">
  <img src="./docs/assets/olap-latency_dark.svg#gh-dark-mode-only" width="760" alt="OLAP query latency comparison chart" />
  <img src="./docs/assets/olap-latency_light.svg#gh-light-mode-only" width="760" alt="OLAP query latency comparison chart" />
</p>

| Query | Cloud SQL PG 16 | AlloyDB (Row) | AlloyDB (Columnar) | Shared Buffer Hits (Cloud SQL to Columnar) |
| :--- | :---: | :---: | :---: | :---: |
| Q1: Full-scan `NUMERIC` multi-agg | 8,031.9 ms | 5,433.2 ms | 6,176.4 ms | 285,609 to 30 |
| Q2: 6-month selective filter | 1,364.6 ms | 806.7 ms | 307.7 ms (4.43x) | 285,611 to 0 |
| Q3: 3-way star join (10M x 2M x 200K) | 2,954.2 ms | 1,684.8 ms | 995.1 ms (2.97x) | 326,024 to 4,103 |
| Q4: Wide-table 3-column scan | 1,634.6 ms | 1,051.3 ms | 1,022.3 ms (1.60x) | 285,593 to 14 |
| Q5: B-tree point lookup (control) | 0.067 ms | 0.030 ms | 0.031 ms | 12 to 12 |

Selective analytical queries benefit the most: Q2 achieves 4.43x lower latency with zero shared buffer hits via native SIMD columnar filtering, and Q3 runs 2.97x faster as AlloyDB builds a 1,024 KB Bloom filter on `orders` and prunes 2,216,345 dictionary rows during the `order_lineitems` scan. Q1 shows an important boundary condition: when 91% of rows pass the date filter and multiple arbitrary-precision `NUMERIC` expressions dominate CPU time, AlloyDB Row (5,433.2 ms) edges out Columnar (6,176.4 ms), even though both remain faster than Cloud SQL (8,031.9 ms). On Q5, the planner recognizes the selective index path (`0.000%` estimated selectivity) and stays on B-tree index scans in 0.031 ms.

### Concurrent HTAP Contention

To measure how analytical scans affect live transactions on a single 4 vCPU primary, `bench/run_htap.py` establishes a 30-second OLTP baseline (32 `pgbench` clients) and then runs the same 32 OLTP writers alongside a continuous analytical aggregation loop for 45 seconds.

<p align="center">
  <img src="./docs/assets/htap-impact_dark.svg#gh-dark-mode-only" width="760" alt="Concurrent HTAP interference chart" />
  <img src="./docs/assets/htap-impact_light.svg#gh-light-mode-only" width="760" alt="Concurrent HTAP interference chart" />
</p>

On a single 4 vCPU primary, CPU sharing causes a comparable OLTP dip on both engines (21.2% on AlloyDB from 3,906 to 3,077 TPS; 23.2% on Cloud SQL from 4,108 to 3,155 TPS). The separation shows up on the analytical side: AlloyDB Columnar completes 9 queries at a 5,436 ms median versus 4 queries at an 11,923 ms median on Cloud SQL (2.19x faster) while avoiding shared buffer eviction of hot OLTP heap pages. For strict OLTP latency isolation in production, analytical traffic should be routed to an AlloyDB Read Pool node with its own columnar cache.

## Architectural Comparison

While live measurements in this repository benchmark AlloyDB against Cloud SQL for PostgreSQL 16 on GCP, the diagram and summary below compare the architectural layers of Cloud SQL (standard PostgreSQL), AWS Aurora PostgreSQL, and AlloyDB for PostgreSQL side by side.

<p align="center">
  <img src="./docs/assets/engine-comparison_dark.svg#gh-dark-mode-only" width="760" alt="Architecture comparison across Cloud SQL, AWS Aurora, and AlloyDB" />
  <img src="./docs/assets/engine-comparison_light.svg#gh-light-mode-only" width="760" alt="Architecture comparison across Cloud SQL, AWS Aurora, and AlloyDB" />
</p>

| Dimension | Cloud SQL (Standard PG) | AWS Aurora PostgreSQL | AlloyDB for PostgreSQL |
| :--- | :--- | :--- | :--- |
| Storage Layer | Attached PD-SSD block disk | 6-way quorum distributed storage | Multi-zone Colossus + Log Processing Service |
| Write Path | WAL + 8 KB FPI and checkpoint flushes | WAL delta materialized in storage | WAL delta materialized asynchronously by LPS |
| Built-in HTAP Analytics | Row scans only | Row scans (Redshift Zero-ETL for OLAP) | Built-in in-memory columnar engine (SIMD, Bloom Filter) |
| Read Scaling | Disk-replicated Read Replicas | Shared-storage Read Replicas (up to 15) | Shared-storage Read Pools (up to 20 per pool) |
| Portability | Standard PostgreSQL | AWS cloud only | Standard PostgreSQL 16 + AlloyDB Omni containers |

## Repository Layout

All scripts, schemas, raw measurements, and asset generators are organized by stage so you can inspect or re-run any part independently:

```text
alloy-bench/
├── README.md
├── scripts/
│   ├── 01_provision.sh        # Provision VPC peering, AlloyDB, Cloud SQL, and GCE runner VM
│   ├── 02_teardown.sh         # Delete all GCP benchmark resources immediately
│   ├── generate_logo.py       # Generate Light and Dark half-block SVG logos
│   ├── generate_diagrams.py   # Generate Light and Dark architecture SVGs
│   └── plot_benchmarks.py     # Generate Light and Dark benchmark chart SVGs from JSON
├── sql/
│   ├── schema_olap.sql        # 12.25M-row HTAP/OLAP star schema
│   └── populate_columnar.sql  # Populate AlloyDB columnar units and inspect g_columnar_relations
├── bench/
│   ├── run_oltp.sh            # pgbench scale 200 (RW, RO, and 150s sustained write stress)
│   ├── run_olap.py            # Q1-Q5 latency and EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE)
│   ├── run_htap.py            # Concurrent 32-client OLTP + continuous OLAP loop
│   └── parse_oltp.py          # Parse pgbench logs and 1-second TPS series into JSON
├── results/                   # Saved JSON summaries, raw pgbench logs, and EXPLAIN plans
└── docs/
    └── assets/                # Light and Dark SVG logos, diagrams, and benchmark charts
```

## Regenerating Visual Assets

Every SVG embedded in this README is generated programmatically from the scripts under `scripts/` and the measured JSON files under `results/`. After collecting new results, regenerate all Light and Dark SVGs with:

```bash
python3 scripts/generate_logo.py --out-dir docs/assets
python3 scripts/generate_diagrams.py --out-dir docs/assets
python3 scripts/plot_benchmarks.py --results-dir results --out-dir docs/assets
```

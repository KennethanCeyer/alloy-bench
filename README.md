<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="440" alt="alloy-bench logo" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="440" alt="alloy-bench logo" />
</p>

<p align="center">
  Reproducible 3-way GCP benchmark suite comparing self-managed Vanilla PostgreSQL 16, Cloud SQL for PostgreSQL 16, and AlloyDB for PostgreSQL 16 across OLTP scaling, WAL write amplification, OLAP execution plans, and HTAP contention.
</p>

`alloy-bench` packages the provisioning scripts, SQL schemas, workload runners, live `pg_settings` GUC dumps, `pg_stat_wal` telemetry, raw `pgbench` logs, and `EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE)` plans used to benchmark AlloyDB for PostgreSQL 16 against both Cloud SQL for PostgreSQL 16 and self-managed Vanilla PostgreSQL 16 on matched 4 vCPU GCP hardware. You can inspect every measured artifact directly under `results/` without spending cloud credits, or launch an identical 3-way testbed in your own GCP project and tear it down immediately afterward.

Companion architectural deep-dive articles: [English](https://blog.sungmin.me/en/posts/alloydb-for-postgresql-architecture-and-benchmark) and [Korean](https://blog.sungmin.me/ko/posts/alloydb-for-postgresql-architecture-and-benchmark).

## Quick Start

To inspect the saved GUC dumps, `pg_stat_wal` telemetry, and `EXPLAIN` execution plans locally without provisioning cloud resources:

```bash
git clone https://github.com/KennethanCeyer/alloy-bench.git
cd alloy-bench
cat results/gucs_all.json
cat results/plans/alloydb_columnar/Q3_star_join_3way.txt
```

To reproduce the full 3-way benchmark on Google Cloud, export your project variables and run the provisioning script. It enables the required APIs, sets up Private Service Access on the `default` VPC, and provisions the `n2-standard-8` runner VM, the `n2-highmem-4` Vanilla PostgreSQL 16 VM, the Cloud SQL PostgreSQL 16 instance, and the AlloyDB PostgreSQL 16 cluster in `us-central1`:

```bash
export GCP_PROJECT="your-gcp-project"
export GCP_REGION="us-central1"
export GCP_ZONE="us-central1-a"
export BENCH_PASSWORD="strong-random-password"

# 1. Provision Vanilla PG 16, Cloud SQL PG 16, AlloyDB PG 16, and the runner VM
./scripts/01_provision.sh

# 2. SSH into alloy-bench-runner and run the sequential 3-way benchmark suite
#    VANILLA_HOST=... CLOUDSQL_HOST=... ALLOYDB_HOST=... BENCH_PASSWORD=... bash bench/run_all_remote.sh

# 3. Delete all provisioned GCP resources immediately after downloading results
./scripts/02_teardown.sh
```

Always run `./scripts/02_teardown.sh` as soon as collection finishes so AlloyDB, Cloud SQL, and Compute Engine billing stops immediately.

## Testbed Topology and GUC Parity

All three 4 vCPU PostgreSQL 16 targets and the dedicated `n2-standard-8` benchmark runner live inside the same `default` VPC in `us-central1` (`us-central1-a`). Every timed suite executes sequentially against one target at a time so client-side CPU or network saturation never distorts the measurements.

<p align="center">
  <img src="./docs/assets/testbed-topology_dark.svg#gh-dark-mode-only" width="760" alt="Three-way GCP testbed topology" />
  <img src="./docs/assets/testbed-topology_light.svg#gh-light-mode-only" width="760" alt="Three-way GCP testbed topology" />
</p>

Exact hardware configurations and live `pg_settings` values captured from each target (`results/gucs_all.json`):

| Parameter | Vanilla PG 16 (GCE) | Cloud SQL PG 16 | AlloyDB PG 16 |
| :--- | :--- | :--- | :--- |
| Compute and Network | `n2-highmem-4`, same-zone direct VPC | `db-custom-4-26624`, Enterprise Zonal, PSA | 4 vCPU Zonal Primary, PSA |
| vCPU / RAM | 4 vCPU / 32 GB RAM | 4 vCPU / 26 GB RAM (6.5 GiB/vCPU cap) | 4 vCPU / 32 GB RAM (8 GB Columnar reserved) |
| Storage | 250 GB PD-SSD (`ext4`, direct mount) | 250 GB PD-SSD (managed) | Regional Colossus + LPS |
| PostgreSQL Build | 16.16 (Ubuntu GCC 13.3, LLVM JIT on) | 16.16 (Debian Clang 12.0) | 16.15 (AlloyDB engine) |
| `shared_buffers` | 8.00 GB | 8.48 GB | 17.08 GB |
| `work_mem` / `synchronous_commit` | `4 MB` / `on` | `4 MB` / `on` | `4 MB` / `on` |
| `max_wal_size` | `4096 MB` | `1504 MB` | `1504 MB` |
| `full_page_writes` | `on` | `on` | `off` |
| `random_page_cost` | `1.1` (SSD-tuned) | `4.0` (managed default) | `4.0` (managed default) |

Reserving 8 GB of AlloyDB's 32 GB for `google_columnar_engine` leaves 24 GB for row buffers and OS cache, matching the memory range of Cloud SQL (26 GB). Both the `pgbench` scale 200 dataset (~3 GB) and the 12.25M-row analytical schema (~2.5 GB) fit completely in RAM on all three targets. Vanilla PG 16 serves as the unmanaged direct-VPC control baseline, while Cloud SQL and AlloyDB run their default managed configurations.

## Measured Results

### OLTP Concurrency Scaling

Each target ran `pgbench` scale 200 (20M account rows) with prepared statements (`-M prepared`) for 30 seconds after a 20-second warmup across 16, 32, 64, and 128 clients.

<p align="center">
  <img src="./docs/assets/oltp-scaling_dark.svg#gh-dark-mode-only" width="760" alt="OLTP concurrency scaling chart" />
  <img src="./docs/assets/oltp-scaling_light.svg#gh-light-mode-only" width="760" alt="OLTP concurrency scaling chart" />
</p>

| Workload | Clients | Vanilla PG 16 (GCE) | Cloud SQL PG 16 | AlloyDB PG 16 | AlloyDB / Cloud SQL |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Read-Write | 16 | 4,775.3 (3.35 ms) | 2,946.9 (5.43 ms) | 3,858.9 (4.14 ms) | 1.31x |
| Read-Write | 32 | 8,632.6 (3.70 ms) | 3,539.5 (9.04 ms) | 4,731.9 (6.76 ms) | 1.34x |
| Read-Write | 64 | 9,038.1 (7.05 ms) | 3,454.7 (18.50 ms) | 5,401.0 (11.83 ms) | 1.56x |
| Read-Write | 128 | 8,051.9 (15.75 ms) | 3,091.8 (41.29 ms) | 3,889.7 (32.82 ms) | 1.26x |
| Read-Only | 16 | 60,912.0 (0.26 ms) | 30,482.4 (0.52 ms) | 35,110.5 (0.46 ms) | 1.15x |
| Read-Only | 32 | 69,879.1 (0.46 ms) | 34,491.2 (0.93 ms) | 44,331.3 (0.72 ms) | 1.29x |
| Read-Only | 64 | 67,087.2 (0.95 ms) | 29,250.3 (2.18 ms) | 53,101.7 (1.20 ms) | 1.82x |
| Read-Only | 128 | 62,638.0 (1.99 ms) | 25,057.3 (5.09 ms) | 51,319.5 (2.49 ms) | 2.05x |

Direct same-zone VPC networking gives self-managed Vanilla PG 16 the lowest single-zone latency (0.26 ms Read-Only at 16 clients) and the highest raw TPS ceiling, trading away multi-zone durability and managed operations. Between the managed services, AlloyDB leads Cloud SQL at every concurrency level, peaking at 1.56x Read-Write TPS (5,401 vs 3,455 at 64 clients) and 2.05x Read-Only TPS (51,320 vs 25,057 at 128 clients).

### Sustained Writes and `pg_stat_wal` Amplification

Standard PostgreSQL writes 8 KB Full Page Images (FPI) to WAL after checkpoints to guard against torn pages on block disks, and flushes dirty buffers back to PD-SSD during checkpoints. AlloyDB streams WAL deltas to the Log Processing Service (LPS), which builds 8 KB pages asynchronously on multi-zone Colossus storage, allowing `full_page_writes = off` while preserving `synchronous_commit = on`.

<p align="center">
  <img src="./docs/assets/write-path-comparison_dark.svg#gh-dark-mode-only" width="760" alt="Write path comparison between standard PostgreSQL and AlloyDB" />
  <img src="./docs/assets/write-path-comparison_light.svg#gh-light-mode-only" width="760" alt="Write path comparison between standard PostgreSQL and AlloyDB" />
</p>

<p align="center">
  <img src="./docs/assets/checkpoint-feedback-loop_dark.svg#gh-dark-mode-only" width="760" alt="Block storage FPI checkpoint thrashing loop vs AlloyDB flat WAL delta stream" />
  <img src="./docs/assets/checkpoint-feedback-loop_light.svg#gh-light-mode-only" width="760" alt="Block storage FPI checkpoint thrashing loop vs AlloyDB flat WAL delta stream" />
</p>

Under 64 concurrent writers for 150 seconds with 1-second TPS sampling (`bench/run_oltp.sh`), Vanilla PG 16 averaged 15,581 TPS (4.10 ms), AlloyDB averaged 11,353 TPS (5.63 ms, 1.95x Cloud SQL), and Cloud SQL averaged 5,814 TPS (11.00 ms). Notice the five ~22% sawtooth dips occurring roughly every 31 seconds on Vanilla PG 16 as it hits `max_wal_size = 4GB` and triggers forced checkpoints.

<p align="center">
  <img src="./docs/assets/write-stability_dark.svg#gh-dark-mode-only" width="760" alt="150-second sustained write throughput chart" />
  <img src="./docs/assets/write-stability_light.svg#gh-light-mode-only" width="760" alt="150-second sustained write throughput chart" />
</p>

Capturing `pg_stat_wal` and `pg_stat_bgwriter` before and after the 150-second run quantifies the exact storage amplification gap:

<p align="center">
  <img src="./docs/assets/wal-amplification_dark.svg#gh-dark-mode-only" width="760" alt="WAL amplification and FPI telemetry chart" />
  <img src="./docs/assets/wal-amplification_light.svg#gh-light-mode-only" width="760" alt="WAL amplification and FPI telemetry chart" />
</p>

| Telemetry Metric (150s, 64 Clients) | Vanilla PG 16 (GCE) | Cloud SQL PG 16 | AlloyDB PG 16 | AlloyDB Reduction (vs Vanilla / CSQL) |
| :--- | :---: | :---: | :---: | :---: |
| Sustained TPS (Total Transactions) | 15,580.5 (2,334,357) | 5,813.5 (870,218) | 11,352.6 (1,698,668) | 0.73x / 1.95x |
| Total WAL Generated (`wal_bytes`) | 9.79 GiB | 6.44 GiB | 404 MiB | 24.8x / 16.3x smaller |
| WAL Volume per Transaction | 4,502.7 B/tx | 7,945.5 B/tx | 249.4 B/tx | 18.1x / 31.9x smaller |
| Full Page Images (`wal_fpi`) | 1,246,833 | 834,059 | 19 | 99.998% reduction |
| Forced Checkpoints (`checkpoints_req`) | 5 | 9 | 0 | Eliminated |
| Checkpoint Dirty Buffers (`buffers_checkpoint`) | 1,134,269 pages | 772,507 pages | 26 pages | 99.998% reduction |
| `pgbench -i -s 200` Bulk Init Time | 31.40 s | 45.82 s | 21.85 s | 1.44x / 2.10x faster |

### OLAP Queries and Columnar Engine Plans

The OLAP suite (`sql/schema_olap.sql` and `bench/run_olap.py`) loads 12.25M rows across `customers` (200K), `products` (50K), `orders` (2M), and a 16-column `order_lineitems` fact table (10M rows, 2,231 MB heap). Schema load times were 57.36s on Vanilla PG 16, 66.38s on AlloyDB, and 117.04s on Cloud SQL. AlloyDB's columnar engine compresses `order_lineitems` into 164 MB (`orders` 50 MB, `customers` 2.1 MB, 0 invalid blocks) and registers a Custom Scan path in PostgreSQL's cost-based planner.

<p align="center">
  <img src="./docs/assets/heap-vs-columnar-memory_dark.svg#gh-dark-mode-only" width="760" alt="PostgreSQL 8 KB heap page vs AlloyDB 1 MB columnar unit memory layout" />
  <img src="./docs/assets/heap-vs-columnar-memory_light.svg#gh-light-mode-only" width="760" alt="PostgreSQL 8 KB heap page vs AlloyDB 1 MB columnar unit memory layout" />
</p>

<p align="center">
  <img src="./docs/assets/columnar-engine-flow_dark.svg#gh-dark-mode-only" width="760" alt="AlloyDB columnar engine query execution flow" />
  <img src="./docs/assets/columnar-engine-flow_light.svg#gh-light-mode-only" width="760" alt="AlloyDB columnar engine query execution flow" />
</p>

Each query ran 1 warmup plus 5 measured iterations with `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`:

<p align="center">
  <img src="./docs/assets/olap-latency_dark.svg#gh-dark-mode-only" width="760" alt="OLAP query latency comparison chart" />
  <img src="./docs/assets/olap-latency_light.svg#gh-light-mode-only" width="760" alt="OLAP query latency comparison chart" />
</p>

| Query | Vanilla PG 16 | Cloud SQL PG 16 | AlloyDB (Row) | AlloyDB (Columnar) | Shared Buffer Hits (Vanilla / CSQL to Columnar) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Q1: Full-scan `NUMERIC` multi-agg (91% pass) | 5,073.2 ms | 7,716.9 ms | 5,442.2 ms | 6,124.7 ms | 285,609 / 285,609 to 30 |
| Q2: 6-month selective filter (6.6% pass) | 897.1 ms | 1,327.9 ms | 822.4 ms | 321.0 ms | 1,681,835 / 285,611 to 0 |
| Q3: 3-way star join (10M x 2M x 200K) | 1,560.5 ms | 2,748.6 ms | 1,757.2 ms | 1,049.3 ms | 326,024 / 326,024 to 4,103 |
| Q4: Wide-table 3-column projection | 960.4 ms | 1,606.5 ms | 1,039.9 ms | 1,038.2 ms | 285,593 / 285,593 to 14 |
| Q5: B-tree point lookup (control) | 0.021 ms | 0.097 ms | 0.030 ms | 0.031 ms | 12 / 12 to 12 |

Selective filtering and multi-table joins see major gains: Q2 finishes in 321.0 ms (4.14x faster than Cloud SQL, 2.80x faster than Vanilla PG 16) with zero shared buffer hits via native SIMD columnar filtering, and Q3 runs in 1,049.3 ms (2.62x faster than Cloud SQL, 1.49x faster than Vanilla PG 16) by pushing a 1,024 KB Bloom filter from `orders` into the `order_lineitems` scan, cutting probe rows by 66.8% and hash join temp spill by 56.5%. Q1 illustrates the boundary condition: when 91.7% of rows survive into heavy PostgreSQL `NUMERIC` expressions, Vanilla PG 16 with LLVM JIT (5,073.2 ms) and AlloyDB Row (5,442.2 ms) outpace AlloyDB Columnar (6,124.7 ms) because tuple decompression and materialization dominate CPU time. Q5 stays on B-tree index scans in 0.031 ms.

### Concurrent HTAP Contention

To measure mixed-workload contention on a single 4 vCPU primary, `bench/run_htap.py` records a 30-second OLTP baseline (32 `pgbench` clients) and then runs the same 32 OLTP writers alongside a continuous Q1 aggregation loop for 45 seconds.

<p align="center">
  <img src="./docs/assets/htap-impact_dark.svg#gh-dark-mode-only" width="760" alt="Concurrent HTAP interference chart" />
  <img src="./docs/assets/htap-impact_light.svg#gh-light-mode-only" width="760" alt="Concurrent HTAP interference chart" />
</p>

On a single 4 vCPU primary, CPU sharing reduces OLTP throughput on every engine, with AlloyDB showing the smallest relative drop (-21.68% from 5,006 to 3,921 TPS) compared to Cloud SQL (-26.75% from 3,449 to 2,527 TPS) and Vanilla PG 16 (-29.13% from 8,810 to 6,244 TPS), while avoiding shared buffer eviction of hot OLTP pages. For strict OLTP latency isolation in production, analytical queries should be routed to an AlloyDB Read Pool node with its own columnar cache over shared storage.

## Four-Way Architectural Comparison

Alongside the live 3-way GCP measurements, the diagram and matrix below compare Vanilla PostgreSQL 16, Cloud SQL for PostgreSQL 16, AWS Aurora PostgreSQL (based on ACM SIGMOD 2017/2018 papers), and AlloyDB for PostgreSQL across storage, write path, analytics, and portability.

<p align="center">
  <img src="./docs/assets/alloydb-architecture_dark.svg#gh-dark-mode-only" width="760" alt="AlloyDB compute and storage architecture" />
  <img src="./docs/assets/alloydb-architecture_light.svg#gh-light-mode-only" width="760" alt="AlloyDB compute and storage architecture" />
</p>

<p align="center">
  <img src="./docs/assets/engine-comparison_dark.svg#gh-dark-mode-only" width="760" alt="Four-way architecture comparison across Vanilla PG, Cloud SQL, AWS Aurora, and AlloyDB" />
  <img src="./docs/assets/engine-comparison_light.svg#gh-light-mode-only" width="760" alt="Four-way architecture comparison across Vanilla PG, Cloud SQL, AWS Aurora, and AlloyDB" />
</p>

| Dimension | Vanilla PG 16 (GCE) | Cloud SQL PG 16 | AWS Aurora PostgreSQL | AlloyDB for PostgreSQL |
| :--- | :--- | :--- | :--- | :--- |
| Storage Layer | Attached PD-SSD block disk | Managed PD-SSD block disk | 3-AZ 10 GB segments, 6 copies | Regional Colossus + distributed LPS |
| Write Path | WAL + 8 KB FPI + checkpoints | WAL + 8 KB FPI + checkpoints | 4/6 write quorum, redo log (VDL/CPL) | Multi-zone WAL delta, async LPS pages |
| `full_page_writes` | `on` | `on` | Eliminated in storage | `off` by default |
| Built-in HTAP Analytics | Row scans only | Row scans only | Row scans (Redshift Zero-ETL) | In-memory columnar (SIMD, Bloom Filter) |
| Read Scaling | Streaming replicas (copied disk) | Read Replicas (copied disk) | Shared-storage Read Replicas (up to 15) | Shared-storage Read Pools (up to 20/pool) |
| Portability | Anywhere (self-managed) | Standard PG dump/replication | AWS cloud only | Standard PG 16 + AlloyDB Omni containers |

## Repository Layout

```text
alloy-bench/
├── README.md
├── scripts/
│   ├── 01_provision.sh        # Provision VPC peering, Vanilla PG 16, Cloud SQL, AlloyDB, and runner VM
│   ├── 02_teardown.sh         # Delete all GCP benchmark resources immediately
│   ├── generate_logo.py       # Generate Light and Dark half-block SVG logos
│   ├── generate_diagrams.py   # Generate Light and Dark architecture and topology SVGs
│   └── plot_benchmarks.py     # Generate Light and Dark 3-way benchmark chart SVGs from JSON
├── sql/
│   ├── schema_olap.sql        # 12.25M-row HTAP/OLAP star schema
│   └── populate_columnar.sql  # Populate AlloyDB columnar units and inspect g_columnar_relations
├── bench/
│   ├── run_all_remote.sh      # Run the complete sequential 3-way suite from alloy-bench-runner
│   ├── run_oltp.sh            # pgbench scale 200 (RW, RO, 150s write stress + pg_stat_wal capture)
│   ├── run_olap.py            # Q1-Q5 latency and EXPLAIN (ANALYZE, BUFFERS, COLUMNAR_ENGINE)
│   ├── run_htap.py            # Concurrent 32-client OLTP + continuous OLAP loop
│   └── parse_oltp.py          # Parse pgbench logs, 1s TPS series, and WAL telemetry into JSON
├── results/                   # Saved JSON summaries, GUC dumps, raw pgbench logs, and EXPLAIN plans
└── docs/
    └── assets/                # Light and Dark SVG logos, architecture diagrams, and benchmark charts
```

## Regenerating Visual Assets

Every SVG in this repository is generated programmatically from `scripts/` and the measured JSON files under `results/`. Regenerate all Light and Dark SVGs with:

```bash
python3 scripts/generate_logo.py --out-dir docs/assets
python3 scripts/generate_diagrams.py --out-dir docs/assets
python3 scripts/plot_benchmarks.py --results-dir results --out-dir docs/assets
```

## Technical References

- Google Cloud Blog (2022), *AlloyDB for PostgreSQL under the hood: Intelligent, database-aware storage* — https://cloud.google.com/blog/products/databases/alloydb-for-postgresql-under-the-hood-intelligent-database-aware-storage
- Google Cloud Blog (2022), *AlloyDB for PostgreSQL under the hood: Columnar engine* — https://cloud.google.com/blog/products/databases/alloydb-for-postgresql-under-the-hood-columnar-engine
- Dean Hildebrand and Denis Serenyi (2021), *Colossus under the hood: a peek into Google's scalable storage system* — https://cloud.google.com/blog/products/storage-data-transfer/a-peek-behind-colossus-googles-file-system
- Alexandre Verbitski et al. (2017), *Amazon Aurora: Design Considerations for High Throughput Cloud-Native Relational Databases*, ACM SIGMOD 2017 — https://dl.acm.org/doi/10.1145/3035918.3056101
- Alexandre Verbitski et al. (2018), *Amazon Aurora: On Avoiding Distributed Consensus for I/Os, Commits, and Membership Changes*, ACM SIGMOD 2018 — https://dl.acm.org/doi/10.1145/3183713.3196937
- Michael Stonebraker, Daniel J. Abadi et al. (2005), *C-Store: A Column-Oriented DBMS*, VLDB 2005 — https://www.vldb.org/conf/2005/pages/p553-stonebraker.pdf
- Ruiqi Guo et al. (2020), *Accelerating Large-Scale Inference with Anisotropic Vector Quantization (ScaNN)*, ICML 2020 — https://arxiv.org/abs/1908.10396
- PostgreSQL 16 Official Documentation, *WAL Internals* and *Writing a Custom Scan Provider* — https://www.postgresql.org/docs/16/wal-internals.html

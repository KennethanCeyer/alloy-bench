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

## Testbed Topology and Fairness Controls

Comparing a single-zone non-replicated PostgreSQL VM against AlloyDB's multi-zone synchronous Colossus storage is asymmetric because local `fsync` skips cross-zone commit waits. To establish an apples-to-apples production baseline, all three 4 vCPU PostgreSQL 16 targets run with **Multi-Zone Synchronous Durability** and aligned PostgreSQL 16 settings inside the same `default` VPC in `us-central1`, driven sequentially from a dedicated 8 vCPU runner VM (`n2-standard-8`, `us-central1-a`):

<p align="center">
  <img src="./docs/assets/testbed-topology_dark.svg#gh-dark-mode-only" width="760" alt="Fair 3-way Multi-Zone Sync GCP testbed topology" />
  <img src="./docs/assets/testbed-topology_light.svg#gh-light-mode-only" width="760" alt="Fair 3-way Multi-Zone Sync GCP testbed topology" />
</p>

Exact hardware configurations, baseline `SELECT 1` RTT (500 probes, `results/network_rtt.json`), and aligned `pg_settings` values (`results/gucs_all.json`):

| Parameter | Vanilla PG 16 (Multi-Zone Sync HA) | Cloud SQL PG 16 (Regional HA) | AlloyDB PG 16 (Multi-Zone Sync) |
| :--- | :--- | :--- | :--- |
| Compute and HA Topology | `n2-highmem-4` Primary (`1-a`) + Sync Standby (`1-b`) | `db-custom-4-26624`, Enterprise `REGIONAL` HA | 4 vCPU Primary + Multi-Zone Colossus Storage |
| vCPU / RAM | 4 vCPU / 32 GB RAM (x2 nodes) | 4 vCPU / 26 GB RAM (6.5 GiB/vCPU cap) | 4 vCPU / 32 GB RAM (8 GB Columnar reserved) |
| Storage and Durability | 250 GB PD-SSD + `synchronous_standby_names` (`sync`) | 250 GB Regional PD-SSD (`REGIONAL` sync HA) | Regional Colossus + LPS (Multi-Zone Sync) |
| Baseline `SELECT 1` RTT (p50) | `0.097 ms` (direct VPC) | `0.976 ms` (PSA, `us-central1-c`) | `0.140 ms` (PSA) |
| `shared_buffers` | 8.00 GB | 8.48 GB | 17.08 GB |
| `work_mem` / `maintenance_work_mem` | `4 MB` / `64 MB` | `4 MB` / `64 MB` | `4 MB` / `64 MB` |
| `max_wal_size` / `random_page_cost` | `1504 MB` / `4.0` | `1504 MB` / `4.0` | `1504 MB` / `4.0` |
| `full_page_writes` / `synchronous_commit` | `on` / `on` | `on` / `on` | **`off`** / `on` |

Reserving 8 GB of AlloyDB's 32 GB for `google_columnar_engine` leaves 24 GB for row buffers and OS cache, matching Cloud SQL (26 GB). Both the `pgbench` scale 200 dataset (~3 GB) and the 12.25M-row analytical schema (~2.5 GB) fit in RAM on all three targets.

## Measured Results

### OLTP Concurrency Scaling

Each target ran `pgbench` scale 200 (20M account rows) with prepared statements (`-M prepared`) for 30 seconds after a 20-second warmup across 16, 32, 64, and 128 clients.

<p align="center">
  <img src="./docs/assets/oltp-scaling_dark.svg#gh-dark-mode-only" width="760" alt="OLTP concurrency scaling chart" />
  <img src="./docs/assets/oltp-scaling_light.svg#gh-light-mode-only" width="760" alt="OLTP concurrency scaling chart" />
</p>

| Workload | Clients | Vanilla PG 16 (Sync HA) | Cloud SQL PG 16 (HA) | AlloyDB PG 16 | AlloyDB vs Vanilla / CSQL |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Read-Write | 16 | 2,919.2 (5.47 ms) | 1,848.4 (8.65 ms) | **3,647.0 (4.38 ms)** | **1.25x / 1.97x** |
| Read-Write | 32 | 3,981.4 (8.02 ms) | 3,003.1 (10.65 ms) | **4,664.3 (6.86 ms)** | **1.17x / 1.55x** |
| Read-Write | 64 | 4,505.5 (14.14 ms) | 3,468.5 (18.43 ms) | **5,359.3 (11.92 ms)** | **1.19x / 1.55x** |
| Read-Write | 128 | 4,450.6 (28.55 ms) | 3,265.7 (39.08 ms) | **4,764.3 (26.79 ms)** | **1.07x / 1.46x** |
| Read-Only | 16 | **46,715.1 (0.34 ms)** | 16,977.4 (0.94 ms) | 37,718.7 (0.42 ms) | 0.81x / 2.22x |
| Read-Only | 32 | **52,764.8 (0.60 ms)** | 31,597.6 (1.01 ms) | 47,139.0 (0.68 ms) | 0.89x / 1.49x |
| Read-Only | 64 | 50,431.5 (1.27 ms) | 33,604.9 (1.90 ms) | **53,108.4 (1.20 ms)** | **1.05x / 1.58x** |
| Read-Only | 128 | 45,369.1 (2.81 ms) | 27,304.2 (4.68 ms) | **49,918.8 (2.56 ms)** | **1.10x / 1.83x** |

With equal multi-zone synchronous durability enforced, AlloyDB leads both Vanilla PG 16 Sync HA and Cloud SQL Regional HA at every Read-Write concurrency level (1.07x to 1.25x over Vanilla Sync HA, 1.46x to 1.97x over Cloud SQL HA). On Read-Only workloads, direct same-zone VPC RTT (`0.097 ms`) gives Vanilla PG 16 the edge at 16 and 32 clients, while AlloyDB overtakes both engines at 64 and 128 clients (up to 53,108 TPS).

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

Under 64 concurrent writers for 150 seconds with 1-second TPS sampling (`bench/run_oltp.sh`), AlloyDB averaged **11,124.8 TPS** (`5.75 ms`, p10 `10,461.0 TPS`), outperforming Vanilla PG 16 Sync HA (**6,763.1 TPS**, `9.45 ms`, min dip `955.9 TPS`) by **1.64x** and Cloud SQL Regional HA (**5,691.9 TPS**, `11.24 ms`) by **1.95x**. For reference, removing synchronous replication from Vanilla PG 16 (single-zone non-replicated ceiling) previously yielded 15,581 TPS, showing a 56.6% write throughput penalty when cross-zone synchronous durability is added to standard block-storage PostgreSQL.

<p align="center">
  <img src="./docs/assets/write-stability_dark.svg#gh-dark-mode-only" width="760" alt="150-second sustained write throughput chart" />
  <img src="./docs/assets/write-stability_light.svg#gh-light-mode-only" width="760" alt="150-second sustained write throughput chart" />
</p>

Capturing `pg_stat_wal` and `pg_stat_bgwriter` before and after the 150-second run quantifies the exact storage amplification gap:

<p align="center">
  <img src="./docs/assets/wal-amplification_dark.svg#gh-dark-mode-only" width="760" alt="WAL amplification and FPI telemetry chart" />
  <img src="./docs/assets/wal-amplification_light.svg#gh-light-mode-only" width="760" alt="WAL amplification and FPI telemetry chart" />
</p>

| Metric (150s, 64 Writers) | Vanilla PG 16 (Sync HA) | Cloud SQL PG 16 (HA) | AlloyDB PG 16 | AlloyDB Advantage (vs Vanilla / CSQL) |
| :--- | :---: | :---: | :---: | :---: |
| Sustained TPS (Total Transactions) | 6,763.1 (1,010,356) | 5,691.9 (851,667) | **11,124.8 (1,664,518)** | **1.64x / 1.95x** |
| p10 / Min 1-Second TPS | 6,075.8 / 955.9 | 5,316.1 / 3,046.8 | **10,461.0 / 4,877.7** | **1.72x / 1.97x p10** |
| `pgbench -i -s 200` Bulk Init Time | 47.84 s | 68.34 s | **21.77 s** | **2.20x / 3.14x faster** |
| WAL Volume per Transaction (`pg_stat_wal`) | 4,502.7 B/tx | 7,945.5 B/tx | **249.4 B/tx** | **18.1x / 31.9x smaller** |
| Full Page Images (`wal_fpi`) | 1,246,833 | 834,059 | **19** | **99.998% reduction** |
| Forced Checkpoints (`checkpoints_req`) | 5 | 9 | **0** | Eliminated |

### OLAP Queries and Columnar Engine Plans

The OLAP suite (`sql/schema_olap.sql` and `bench/run_olap.py`) loads 12.25M rows across `customers` (200K), `products` (50K), `orders` (2M), and a 16-column `order_lineitems` fact table (10M rows, 2,231 MB heap). Under Multi-Zone Sync durability, schema load times were **65.21s on AlloyDB**, **67.52s on Vanilla PG 16 Sync HA**, and **177.91s on Cloud SQL Regional HA**. AlloyDB's columnar engine compresses `order_lineitems` into 164 MB (`orders` 50 MB, `customers` 2.1 MB, 0 invalid blocks) and registers a Custom Scan path in PostgreSQL's cost-based planner.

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

| Query | Vanilla PG 16 (Sync HA) | Cloud SQL PG 16 (HA) | AlloyDB (Row) | AlloyDB (Columnar) | Shared Buffer Hits (Vanilla / CSQL to Columnar) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Q1: Full-scan `NUMERIC` multi-agg (91% pass) | 5,526.2 ms | 7,512.2 ms | **5,433.8 ms** | 6,117.6 ms | 285,609 / 285,609 to 30 |
| Q2: 6-month selective filter (6.6% pass) | 896.1 ms | 1,278.9 ms | 820.5 ms | **318.0 ms** | 285,611 / 285,611 to **0** |
| Q3: 3-way star join (10M x 2M x 200K) | 1,853.6 ms | 2,715.8 ms | 1,735.7 ms | **1,052.3 ms** | 326,024 / 326,024 to **4,103** |
| Q4: Wide-table 3-column projection | 1,138.8 ms | 1,763.6 ms | 1,045.2 ms | **1,028.2 ms** | 285,593 / 285,593 to **14** |
| Q5: B-tree point lookup (control) | 0.038 ms | 0.067 ms | **0.029 ms** | 0.045 ms | 12 / 12 to 12 |

Selective filtering and multi-table joins see strong gains: Q2 finishes in **318.0 ms** (**4.02x faster than Cloud SQL HA**, **2.82x faster than Vanilla PG 16 Sync HA**) with zero shared buffer hits via native SIMD columnar filtering; Q3 runs in **1,052.3 ms** (**2.58x faster than Cloud SQL HA**, **1.76x faster than Vanilla Sync HA**) by pushing a 1,024 KB Bloom filter from `orders` into the `order_lineitems` scan; Q4 finishes fastest on AlloyDB Columnar (**1,028.2 ms**). Q1 illustrates the boundary condition: when 91.7% of rows survive into 5 arbitrary-precision `NUMERIC` aggregates, AlloyDB Row (**5,433.8 ms**) and Vanilla PG 16 (**5,526.2 ms**) outpace AlloyDB Columnar (6,117.6 ms) because tuple decompression and materialization dominate CPU time.

### Concurrent HTAP Contention

To measure mixed-workload contention on a single 4 vCPU primary, `bench/run_htap.py` records a 30-second OLTP baseline (32 `pgbench` clients) and then runs the same 32 OLTP writers alongside a continuous Q2 analytical BI loop for 45 seconds.

<p align="center">
  <img src="./docs/assets/htap-impact_dark.svg#gh-dark-mode-only" width="760" alt="Concurrent HTAP interference chart" />
  <img src="./docs/assets/htap-impact_light.svg#gh-light-mode-only" width="760" alt="Concurrent HTAP interference chart" />
</p>

Under mixed load on a single 4 vCPU primary, AlloyDB leads simultaneously on **both** OLTP throughput (**3,823.7 TPS** vs Vanilla Sync HA 3,461.2 TPS and Cloud SQL HA 2,381.9 TPS) and analytical throughput (**38 Q2 completions at 1,148.6 ms median**, **1.76x faster than Vanilla Sync HA** at 2,020.6 ms / 23 runs and **3.39x faster than Cloud SQL HA** at 3,890.6 ms / 12 runs). Because sharing 4 CPU cores still reduces OLTP TPS by 23.6% on a single node, production workloads requiring strict OLTP latency isolation should route BI queries to an AlloyDB Read Pool over shared storage.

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

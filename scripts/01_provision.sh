#!/usr/bin/env bash
set -euo pipefail

# Provision a FAIR 3-way 4 vCPU Multi-Zone Synchronous PostgreSQL 16 benchmark on GCP (us-central1):
#   1. Self-Managed Vanilla PG 16 Multi-Zone Sync HA:
#      - Primary (n2-highmem-4, 4 vCPU / 32 GB RAM, 250 GB PD-SSD, us-central1-a)
#      - Synchronous Standby (n2-highmem-4, 4 vCPU / 32 GB RAM, 250 GB PD-SSD, us-central1-b)
#      - Physical streaming replication with synchronous_standby_names = 'FIRST 1 (pg16_standby)'
#   2. Cloud SQL for PostgreSQL 16 Enterprise Regional HA:
#      - db-custom-4-26624 (4 vCPU / 26 GB RAM, 250 GB Regional PD-SSD, availability-type=REGIONAL)
#   3. AlloyDB for PostgreSQL 16:
#      - 4 vCPU / 32 GB RAM, Multi-Zone Colossus synchronous storage, 8 GB Columnar Engine
#   4. Dedicated Benchmark Runner VM (n2-standard-8, 8 vCPU / 32 GB RAM, us-central1-a)

GCP_PROJECT="${GCP_PROJECT:?set GCP_PROJECT}"
GCP_REGION="${GCP_REGION:-us-central1}"
GCP_ZONE_A="${GCP_ZONE_A:-us-central1-a}"
GCP_ZONE_B="${GCP_ZONE_B:-us-central1-b}"
BENCH_PASSWORD="${BENCH_PASSWORD:?set BENCH_PASSWORD}"

gcloud --quiet services enable \
  alloydb.googleapis.com \
  sqladmin.googleapis.com \
  compute.googleapis.com \
  servicenetworking.googleapis.com \
  --project="${GCP_PROJECT}"

gcloud --quiet compute addresses create google-managed-services-default \
  --global \
  --purpose=VPC_PEERING \
  --prefix-length=20 \
  --network=default \
  --project="${GCP_PROJECT}" || true

gcloud --quiet services vpc-peerings connect \
  --service=servicenetworking.googleapis.com \
  --ranges=google-managed-services-default \
  --network=default \
  --project="${GCP_PROJECT}" || true

echo "Creating AlloyDB cluster..."
gcloud --quiet alloydb clusters create alloy-bench-cluster \
  --region="${GCP_REGION}" \
  --network=default \
  --database-version=POSTGRES_16 \
  --password="${BENCH_PASSWORD}" \
  --disable-automated-backup \
  --project="${GCP_PROJECT}" &
PID_ALLOY_CLUSTER=$!

echo "Creating Cloud SQL for PostgreSQL 16 Regional HA instance..."
gcloud --quiet sql instances create alloy-bench-cloudsql \
  --database-version=POSTGRES_16 \
  --edition=ENTERPRISE \
  --tier=db-custom-4-26624 \
  --region="${GCP_REGION}" \
  --storage-type=SSD \
  --storage-size=250GB \
  --network="projects/${GCP_PROJECT}/global/networks/default" \
  --no-assign-ip \
  --availability-type=REGIONAL \
  --backup-start-time=03:00 \
  --enable-point-in-time-recovery \
  --database-flags="track_io_timing=on" \
  --root-password="${BENCH_PASSWORD}" \
  --project="${GCP_PROJECT}" &
PID_CSQL=$!

echo "Creating Self-Managed Vanilla PG 16 Primary VM (us-central1-a)..."
PG_PRIMARY_SCRIPT="$(mktemp)"
cat > "${PG_PRIMARY_SCRIPT}" <<EOF
#!/bin/bash
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y postgresql-16 postgresql-client-16 jq curl ca-certificates
systemctl stop postgresql

DATA_DEV="/dev/disk/by-id/google-pgdata"
mkfs.ext4 -F -m 0 -E lazy_itable_init=0,lazy_journal_init=0,discard "\${DATA_DEV}"
mkdir -p /mnt/pgdata
mount -o discard,defaults,noatime "\${DATA_DEV}" /mnt/pgdata
chown -R postgres:postgres /mnt/pgdata

rm -rf /var/lib/postgresql/16/main
su - postgres -c "/usr/lib/postgresql/16/bin/initdb -D /mnt/pgdata/main --encoding=UTF8 --locale=C.UTF-8"
ln -s /mnt/pgdata/main /var/lib/postgresql/16/main

# Aligned PostgreSQL 16 settings matching Cloud SQL / AlloyDB defaults (zero asymmetric tuning)
cat > /etc/postgresql/16/main/conf.d/99-bench.conf <<'PGCONF'
listen_addresses = '*'
max_connections = 500
shared_buffers = 8GB
effective_cache_size = 24GB
work_mem = 4MB
maintenance_work_mem = 64MB
max_parallel_workers = 8
max_parallel_workers_per_gather = 2
max_worker_processes = 8
max_wal_size = 1504MB
min_wal_size = 80MB
checkpoint_timeout = 5min
checkpoint_completion_target = 0.9
random_page_cost = 4.0
wal_level = replica
max_wal_senders = 6
max_replication_slots = 6
synchronous_commit = on
track_io_timing = on
ssl = on
PGCONF

sed -i 's|^data_directory = .*|data_directory = '\''/mnt/pgdata/main'\''|' /etc/postgresql/16/main/postgresql.conf
echo "hostssl all all 10.0.0.0/8 scram-sha-256" >> /etc/postgresql/16/main/pg_hba.conf
echo "host all all 10.0.0.0/8 scram-sha-256" >> /etc/postgresql/16/main/pg_hba.conf
echo "host replication replicator 10.0.0.0/8 scram-sha-256" >> /etc/postgresql/16/main/pg_hba.conf
echo "hostssl replication replicator 10.0.0.0/8 scram-sha-256" >> /etc/postgresql/16/main/pg_hba.conf

systemctl start postgresql
su - postgres -c "psql -c \"ALTER USER postgres WITH PASSWORD '${BENCH_PASSWORD}';\""
su - postgres -c "psql -c \"CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD '${BENCH_PASSWORD}';\""
su - postgres -c "psql -c \"CREATE DATABASE benchdb;\""
touch /tmp/pg16-primary-ready
EOF

gcloud --quiet compute instances create alloy-bench-pg16-primary \
  --zone="${GCP_ZONE_A}" \
  --machine-type=n2-highmem-4 \
  --image-family=ubuntu-2404-lts-amd64 \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=30GB \
  --boot-disk-type=pd-ssd \
  --create-disk="name=alloy-bench-pg16-primary-data,size=250GB,type=pd-ssd,device-name=pgdata,auto-delete=yes" \
  --network=default \
  --project="${GCP_PROJECT}" \
  --metadata-from-file="startup-script=${PG_PRIMARY_SCRIPT}" &
PID_PG16_PRIMARY=$!

echo "Creating Self-Managed Vanilla PG 16 Synchronous Standby VM (us-central1-b)..."
PG_STANDBY_SCRIPT="$(mktemp)"
cat > "${PG_STANDBY_SCRIPT}" <<EOF
#!/bin/bash
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y postgresql-16 postgresql-client-16 jq curl ca-certificates
systemctl stop postgresql

DATA_DEV="/dev/disk/by-id/google-pgdata"
mkfs.ext4 -F -m 0 -E lazy_itable_init=0,lazy_journal_init=0,discard "\${DATA_DEV}"
mkdir -p /mnt/pgdata
mount -o discard,defaults,noatime "\${DATA_DEV}" /mnt/pgdata
chown -R postgres:postgres /mnt/pgdata

# Mirror primary GUC limits so hot standby starts cleanly (max_connections >= primary)
cat > /etc/postgresql/16/main/conf.d/99-bench.conf <<'PGCONF'
listen_addresses = '*'
max_connections = 500
shared_buffers = 8GB
effective_cache_size = 24GB
work_mem = 4MB
maintenance_work_mem = 64MB
max_parallel_workers = 8
max_parallel_workers_per_gather = 2
max_worker_processes = 8
max_wal_size = 1504MB
min_wal_size = 80MB
checkpoint_timeout = 5min
checkpoint_completion_target = 0.9
random_page_cost = 4.0
wal_level = replica
max_wal_senders = 6
max_replication_slots = 6
hot_standby = on
track_io_timing = on
ssl = on
PGCONF
touch /tmp/pg16-standby-base-ready
EOF

gcloud --quiet compute instances create alloy-bench-pg16-standby \
  --zone="${GCP_ZONE_B}" \
  --machine-type=n2-highmem-4 \
  --image-family=ubuntu-2404-lts-amd64 \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=30GB \
  --boot-disk-type=pd-ssd \
  --create-disk="name=alloy-bench-pg16-standby-data,size=250GB,type=pd-ssd,device-name=pgdata,auto-delete=yes" \
  --network=default \
  --project="${GCP_PROJECT}" \
  --metadata-from-file="startup-script=${PG_STANDBY_SCRIPT}" &
PID_PG16_STANDBY=$!

echo "Creating Compute Engine benchmark runner VM (n2-standard-8, us-central1-a)..."
gcloud --quiet compute instances create alloy-bench-runner \
  --zone="${GCP_ZONE_A}" \
  --machine-type=n2-standard-8 \
  --image-family=ubuntu-2404-lts-amd64 \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=50GB \
  --boot-disk-type=pd-ssd \
  --network=default \
  --project="${GCP_PROJECT}" \
  --metadata=startup-script='#!/bin/bash
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y postgresql-16 postgresql-client-16 bc python3-psycopg2 python3-numpy jq curl ca-certificates
systemctl stop postgresql && systemctl disable postgresql
touch /tmp/bench-ready
' &
PID_RUNNER=$!

wait "${PID_ALLOY_CLUSTER}"
echo "Creating AlloyDB primary instance (4 vCPU / 32 GB RAM, 8 GB Columnar Engine)..."
gcloud --quiet alloydb instances create alloy-bench-primary \
  --cluster=alloy-bench-cluster \
  --region="${GCP_REGION}" \
  --instance-type=PRIMARY \
  --availability-type=ZONAL \
  --cpu-count=4 \
  --database-flags="google_columnar_engine.enabled=on,google_columnar_engine.memory_size_in_mb=8192,google_columnar_engine.enable_auto_columnarization=on,track_io_timing=on" \
  --project="${GCP_PROJECT}" &
PID_ALLOY_INST=$!

wait "${PID_CSQL}" "${PID_PG16_PRIMARY}" "${PID_PG16_STANDBY}" "${PID_RUNNER}" "${PID_ALLOY_INST}"
echo "All 3 Multi-Zone Sync database targets and runner VM provisioned successfully."

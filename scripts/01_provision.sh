#!/usr/bin/env bash
set -euo pipefail

# Provision a fair 3-way 4 vCPU PostgreSQL 16 benchmark environment on GCP (us-central1):
#   1. Self-Managed Vanilla PostgreSQL 16 on GCE (n2-highmem-4: 4 vCPU / 32 GB RAM, 250 GB PD-SSD)
#   2. Cloud SQL for PostgreSQL 16 Enterprise (db-custom-4-26624: 4 vCPU / 26 GB RAM, 250 GB PD-SSD)
#   3. AlloyDB for PostgreSQL 16 (4 vCPU / 32 GB RAM, Zonal, Columnar Engine 8 GB -> 24 GB row/OS)
#   4. Dedicated Benchmark Runner VM (n2-standard-8: 8 vCPU / 32 GB RAM, Ubuntu 24.04)

GCP_PROJECT="${GCP_PROJECT:?set GCP_PROJECT}"
GCP_REGION="${GCP_REGION:-us-central1}"
GCP_ZONE="${GCP_ZONE:-us-central1-a}"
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

# Launch independent provisioning operations in parallel to minimize total setup time
echo "Creating AlloyDB cluster..."
gcloud --quiet alloydb clusters create alloy-bench-cluster \
  --region="${GCP_REGION}" \
  --network=default \
  --database-version=POSTGRES_16 \
  --password="${BENCH_PASSWORD}" \
  --disable-automated-backup \
  --project="${GCP_PROJECT}" &
PID_ALLOY_CLUSTER=$!

echo "Creating Cloud SQL for PostgreSQL 16 instance..."
gcloud --quiet sql instances create alloy-bench-cloudsql \
  --database-version=POSTGRES_16 \
  --edition=ENTERPRISE \
  --tier=db-custom-4-26624 \
  --zone="${GCP_ZONE}" \
  --storage-type=SSD \
  --storage-size=250GB \
  --network="projects/${GCP_PROJECT}/global/networks/default" \
  --no-assign-ip \
  --availability-type=zonal \
  --no-backup \
  --database-flags="track_io_timing=on" \
  --root-password="${BENCH_PASSWORD}" \
  --project="${GCP_PROJECT}" &
PID_CSQL=$!

echo "Creating Self-Managed Vanilla PostgreSQL 16 VM (n2-highmem-4 + 250GB PD-SSD)..."
PG_STARTUP_FILE="$(mktemp)"
cat > "${PG_STARTUP_FILE}" <<EOF
#!/bin/bash
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y postgresql-16 postgresql-client-16 jq curl ca-certificates

systemctl stop postgresql

# Format and mount dedicated 250 GB PD-SSD for PostgreSQL data directory
DATA_DEV="/dev/disk/by-id/google-pgdata"
mkfs.ext4 -F -m 0 -E lazy_itable_init=0,lazy_journal_init=0,discard "\${DATA_DEV}"
mkdir -p /mnt/pgdata
mount -o discard,defaults,noatime "\${DATA_DEV}" /mnt/pgdata
chown -R postgres:postgres /mnt/pgdata

rm -rf /var/lib/postgresql/16/main
su - postgres -c "/usr/lib/postgresql/16/bin/initdb -D /mnt/pgdata/main --encoding=UTF8 --locale=C.UTF-8"
ln -s /mnt/pgdata/main /var/lib/postgresql/16/main

# Production-tuned PostgreSQL 16 settings matching Cloud SQL / AlloyDB comparison fairness
cat > /etc/postgresql/16/main/conf.d/99-bench.conf <<'PGCONF'
listen_addresses = '*'
max_connections = 300
shared_buffers = 8GB
effective_cache_size = 24GB
work_mem = 4MB
maintenance_work_mem = 1GB
max_parallel_workers = 8
max_parallel_workers_per_gather = 2
max_worker_processes = 8
max_wal_size = 4GB
min_wal_size = 1GB
checkpoint_completion_target = 0.9
random_page_cost = 1.1
effective_io_concurrency = 200
track_io_timing = on
ssl = on
PGCONF

sed -i 's|^data_directory = .*|data_directory = '\''/mnt/pgdata/main'\''|' /etc/postgresql/16/main/postgresql.conf
echo "hostssl all all 10.0.0.0/8 scram-sha-256" >> /etc/postgresql/16/main/pg_hba.conf
echo "host all all 10.0.0.0/8 scram-sha-256" >> /etc/postgresql/16/main/pg_hba.conf

systemctl start postgresql
su - postgres -c "psql -c \"ALTER USER postgres WITH PASSWORD '${BENCH_PASSWORD}';\""
su - postgres -c "psql -c \"CREATE DATABASE benchdb;\""
touch /tmp/pg16-ready
EOF

gcloud --quiet compute instances create alloy-bench-pg16 \
  --zone="${GCP_ZONE}" \
  --machine-type=n2-highmem-4 \
  --image-family=ubuntu-2404-lts-amd64 \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=30GB \
  --boot-disk-type=pd-ssd \
  --create-disk="name=alloy-bench-pg16-data,size=250GB,type=pd-ssd,device-name=pgdata,auto-delete=yes" \
  --network=default \
  --project="${GCP_PROJECT}" \
  --metadata-from-file="startup-script=${PG_STARTUP_FILE}" &
PID_PG16=$!

echo "Creating Compute Engine benchmark runner VM (n2-standard-8)..."
gcloud --quiet compute instances create alloy-bench-runner \
  --zone="${GCP_ZONE}" \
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

wait "${PID_CSQL}" "${PID_PG16}" "${PID_RUNNER}" "${PID_ALLOY_INST}"
echo "All 3 database targets and runner VM provisioned successfully."

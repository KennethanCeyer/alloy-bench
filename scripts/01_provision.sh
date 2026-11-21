#!/usr/bin/env bash
set -euo pipefail

# Provision identical 4 vCPU / 32 GB RAM PostgreSQL 16 environments on GCP:
#   1. AlloyDB for PostgreSQL 16 (4 vCPU / 32 GB RAM, Zonal, Columnar Engine 8 GB -> 24 GB row/OS)
#   2. Cloud SQL for PostgreSQL 16 (db-custom-4-26624, 4 vCPU / 26 GB RAM, Zonal, 250 GB PD-SSD, Private IP)
#   3. Compute Engine benchmark runner (n2-standard-8, Ubuntu 24.04)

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

gcloud --quiet alloydb clusters create alloy-bench-cluster \
  --region="${GCP_REGION}" \
  --network=default \
  --database-version=POSTGRES_16 \
  --password="${BENCH_PASSWORD}" \
  --disable-automated-backup \
  --project="${GCP_PROJECT}"

gcloud --quiet alloydb instances create alloy-bench-primary \
  --cluster=alloy-bench-cluster \
  --region="${GCP_REGION}" \
  --instance-type=PRIMARY \
  --availability-type=ZONAL \
  --cpu-count=4 \
  --database-flags="google_columnar_engine.enabled=on,google_columnar_engine.memory_size_in_mb=8192,google_columnar_engine.enable_auto_columnarization=on" \
  --project="${GCP_PROJECT}"

gcloud --quiet sql instances create alloy-bench-cloudsql \
  --database-version=POSTGRES_16 \
  --edition=ENTERPRISE \
  --tier=db-custom-4-26624 \
  --region="${GCP_REGION}" \
  --storage-type=SSD \
  --storage-size=250GB \
  --network="projects/${GCP_PROJECT}/global/networks/default" \
  --no-assign-ip \
  --availability-type=zonal \
  --no-backup \
  --root-password="${BENCH_PASSWORD}" \
  --project="${GCP_PROJECT}"

gcloud --quiet compute instances create alloy-bench-runner \
  --zone="${GCP_ZONE}" \
  --machine-type=n2-standard-8 \
  --image-family=ubuntu-2404-lts-amd64 \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=50GB \
  --network=default \
  --project="${GCP_PROJECT}" \
  --metadata=startup-script='#!/bin/bash
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y postgresql-16 postgresql-client-16 bc sysbench python3-psycopg2 python3-numpy jq curl ca-certificates
systemctl stop postgresql && systemctl disable postgresql
touch /tmp/bench-ready
'

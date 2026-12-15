#!/usr/bin/env bash
set -euo pipefail

# Clean up all provisioned GCP benchmark resources to stop billing immediately.
GCP_PROJECT="${GCP_PROJECT:-$(gcloud config get-value project)}"
GCP_REGION="${GCP_REGION:-us-central1}"
GCP_ZONE_A="${GCP_ZONE_A:-us-central1-a}"
GCP_ZONE_B="${GCP_ZONE_B:-us-central1-b}"

echo "Deleting AlloyDB primary instance..."
gcloud --quiet alloydb instances delete alloy-bench-primary \
  --cluster=alloy-bench-cluster \
  --region="${GCP_REGION}" \
  --project="${GCP_PROJECT}" || true

echo "Deleting AlloyDB cluster..."
gcloud --quiet alloydb clusters delete alloy-bench-cluster \
  --region="${GCP_REGION}" \
  --force \
  --project="${GCP_PROJECT}" || true

echo "Deleting Cloud SQL instance..."
gcloud --quiet sql instances delete alloy-bench-cloudsql \
  --project="${GCP_PROJECT}" || true

echo "Deleting Self-Managed PostgreSQL 16 Primary & Standby VMs..."
gcloud --quiet compute instances delete alloy-bench-pg16-primary \
  --zone="${GCP_ZONE_A}" \
  --project="${GCP_PROJECT}" || true

gcloud --quiet compute instances delete alloy-bench-pg16-standby \
  --zone="${GCP_ZONE_B}" \
  --project="${GCP_PROJECT}" || true

echo "Deleting Compute Engine runner VM..."
gcloud --quiet compute instances delete alloy-bench-runner \
  --zone="${GCP_ZONE_A}" \
  --project="${GCP_PROJECT}" || true

echo "All benchmark resources deleted."

#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="${PHASE_DIR}/infrastructure/terraform"

echo "Deploying 10-security-governance resources to LocalStack..."
terraform -chdir="${TF_DIR}" init -input=false
terraform -chdir="${TF_DIR}" apply -auto-approve -var="use_localstack=true"

if command -v awslocal >/dev/null 2>&1; then
  awslocal secretsmanager put-secret-value \
    --secret-id "/eaipe/phase10/service-token" \
    --secret-string "eaipe_sec_localstack_demo_token" >/dev/null
  echo "Populated LocalStack secret /eaipe/phase10/service-token"
fi

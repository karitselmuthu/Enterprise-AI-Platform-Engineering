#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="${PHASE_DIR}/infrastructure/terraform"
terraform -chdir="${TF_DIR}" destroy -auto-approve -var="use_localstack=true" || true
docker compose -f "${PHASE_DIR}/infrastructure/localstack/docker-compose.yml" down -v || true

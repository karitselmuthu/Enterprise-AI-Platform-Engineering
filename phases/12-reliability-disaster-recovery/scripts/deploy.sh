#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_NAME="${PLATFORM_ENV:-local}"
echo "Deploying 12-reliability-disaster-recovery for environment=${ENV_NAME}..."
if [[ "${ENV_NAME}" == "localstack" ]]; then
  docker compose -f "${PHASE_DIR}/infrastructure/localstack/docker-compose.yml" up -d
fi

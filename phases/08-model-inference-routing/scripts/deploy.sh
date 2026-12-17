#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_NAME="${PLATFORM_ENV:-local}"
echo "Deploying 08-model-inference-routing for environment=${ENV_NAME}..."
if [[ "${ENV_NAME}" == "docker" ]]; then
  docker compose -f "${PHASE_DIR}/docker-compose.yaml" up --build -d
elif [[ "${ENV_NAME}" == "localstack" ]]; then
  docker compose -f "${PHASE_DIR}/infrastructure/localstack/compose.yaml" up -d
fi

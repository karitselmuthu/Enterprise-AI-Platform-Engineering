#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Setting up 16-e2e-failure-resilience..."
if [[ "${PLATFORM_ENV:-local}" == "localstack" ]]; then
  docker compose -f "${PHASE_DIR}/infrastructure/localstack/docker-compose.yml" up -d
fi
uv sync --all-extras

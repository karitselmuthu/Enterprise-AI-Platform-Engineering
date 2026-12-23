#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Setting up 15-ai-sdlc-integration in ${PHASE_DIR} (env=${PLATFORM_ENV:-local})..."
if [[ "${PLATFORM_ENV:-local}" == "localstack" ]]; then
  docker compose -f "${PHASE_DIR}/infrastructure/localstack/docker-compose.yml" up -d
fi

#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PHASE_DIR}"

echo "Starting Phase 10 Docker container..."
docker compose -f docker-compose.yaml up --build -d
echo "Container started at http://127.0.0.1:8010/docs"

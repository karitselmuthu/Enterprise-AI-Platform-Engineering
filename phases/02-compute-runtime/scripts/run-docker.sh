#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
docker compose -f "${PHASE_DIR}/docker-compose.yaml" up --build -d
echo "Phase 02 runtime container started on http://localhost:8002"

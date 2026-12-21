#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"
echo "Starting Phase 14 Gate E platform harness (Swagger UI: http://127.0.0.1:${PLATFORM_PORT:-8014}/docs)"
exec uv run uvicorn application.main:app --host 127.0.0.1 --port "${PLATFORM_PORT:-8014}"

#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLATFORM_ENV=docker "${PHASE_DIR}/scripts/deploy.sh"
echo "Container running on http://localhost:8005 (Swagger UI: http://localhost:8005/docs)"

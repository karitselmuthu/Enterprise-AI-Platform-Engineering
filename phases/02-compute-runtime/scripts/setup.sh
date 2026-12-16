#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Setting up 02-compute-runtime in ${PHASE_DIR} (env=${PLATFORM_ENV:-local})..."
uv sync --all-extras --offline >/dev/null 2>&1 || true

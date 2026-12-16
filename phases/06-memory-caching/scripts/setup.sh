#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Setting up 06-memory-caching in ${PHASE_DIR} (env=${PLATFORM_ENV:-local})..."

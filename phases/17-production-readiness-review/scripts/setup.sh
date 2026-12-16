#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Setting up 17-production-readiness-review in ${PHASE_DIR} (env=${PLATFORM_ENV:-local})..."

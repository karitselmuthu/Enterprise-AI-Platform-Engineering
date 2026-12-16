#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Setting up 16-e2e-failure-resilience in ${PHASE_DIR} (env=${PLATFORM_ENV:-local})..."

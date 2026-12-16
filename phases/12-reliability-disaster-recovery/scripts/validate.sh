#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Validating 12-reliability-disaster-recovery..."
uv run pytest "${PHASE_DIR}/tests/unit" -v

#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Validating 02-compute-runtime..."
uv run pytest "${PHASE_DIR}/tests/unit" -v

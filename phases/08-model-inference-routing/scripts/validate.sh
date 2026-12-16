#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Validating 08-model-inference-routing..."
uv run pytest "${PHASE_DIR}/tests/unit" -v

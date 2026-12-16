#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Validating 03-workflow-orchestration..."
uv run pytest "${PHASE_DIR}/tests/unit" -v

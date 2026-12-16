#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Validating 14-platform-integration..."
uv run pytest "${PHASE_DIR}/tests/unit" -v

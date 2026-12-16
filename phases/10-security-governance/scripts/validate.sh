#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "Validating 10-security-governance..."
uv run pytest "${PHASE_DIR}/tests/unit" -v

#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

echo "Setting up 10-security-governance environment..."
cd "${ROOT_DIR}"
uv sync --extra dev
echo "Setup complete."

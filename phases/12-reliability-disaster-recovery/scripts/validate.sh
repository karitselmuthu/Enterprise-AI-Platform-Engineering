#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

echo "Validating 12-reliability-disaster-recovery..."
uv run ruff check "${PHASE_DIR}/src" "${PHASE_DIR}/tests"
uv run pytest "${PHASE_DIR}/tests" \
  --junitxml="${PHASE_DIR}/reports/junit.xml" \
  --cov="${PHASE_DIR}/src" \
  --cov-report=xml:"${PHASE_DIR}/reports/coverage.xml" \
  --cov-report=term-missing \
  -v

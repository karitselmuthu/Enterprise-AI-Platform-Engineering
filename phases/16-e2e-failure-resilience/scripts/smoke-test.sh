#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
export ALLOW_FAULT_INJECTION=true
cd "${ROOT_DIR}"
uv run python - <<'PY'
import json
from pathlib import Path
from fastapi.testclient import TestClient
from application.main import create_resilience_app
from config.settings import load_resilience_settings

fixtures = Path("phases/16-e2e-failure-resilience/fixtures")
client = TestClient(create_resilience_app(load_resilience_settings()))
assert client.get("/health").status_code == 200
assert client.get("/ready").status_code == 200
baseline = json.loads((fixtures / "valid" / "baseline-candidate.json").read_text())
resp = client.post("/resilience/execute", json=baseline)
assert resp.status_code == 200 and resp.json()["state"] == "COMPLETED"
print("Phase 16 smoke test passed:", resp.json()["execution_id"])
PY

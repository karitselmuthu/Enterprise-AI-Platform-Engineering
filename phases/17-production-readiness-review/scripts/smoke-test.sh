#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"
uv run python - <<'PY'
import json
from pathlib import Path
from fastapi.testclient import TestClient
from application.main import create_prr_app
from config.settings import load_prr_settings

fixtures = Path("phases/17-production-readiness-review/fixtures")
client = TestClient(create_prr_app(load_prr_settings()))
assert client.get("/health").status_code == 200
assert client.get("/ready").status_code == 200
req = json.loads((fixtures / "valid" / "prr-sandbox.json").read_text())
resp = client.post("/prr/evaluate", json=req)
assert resp.status_code == 200
body = resp.json()
assert body["verdict"] == "CONDITIONAL_APPROVAL"
print("Phase 17 smoke test passed:", body["review_id"], body["verdict"], body["overall_score"])
PY

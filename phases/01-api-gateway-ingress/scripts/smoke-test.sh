#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_app
from handlers.authentication import issue_jwt

app = create_app()
cfg = app.state.container.settings
token = issue_jwt(cfg, subject="smoke-user", tenant_id="acme-fin", role="analyst", scopes=["requests:submit", "requests:validate"])
with TestClient(app) as client:
    h = client.get("/health")
    r = client.get("/ready")
    v = client.post("/api/v1/requests/validate", headers={"Authorization": f"Bearer {token}"}, json={"tenant_id": "acme-fin", "actor_id": "smoke-user", "category": "knowledge-query", "payload": {"question": "ping"}})
    s = client.post("/api/v1/requests", headers={"Authorization": f"Bearer {token}"}, json={"tenant_id": "acme-fin", "actor_id": "smoke-user", "category": "knowledge-query", "payload": {"question": "ping"}})
    assert h.status_code == 200, h.text
    assert r.status_code == 200, r.text
    assert v.status_code == 200, v.text
    assert s.status_code == 202, s.text
    print("Smoke test passed: /health=200, /ready=200, /validate=200, /requests=202")
'

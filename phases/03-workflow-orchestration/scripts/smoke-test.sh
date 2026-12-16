#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_workflow_app

app = create_workflow_app()
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200

    res = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "smoke-user",
            "category": "knowledge-query",
            "payload": {"question": "smoke check"},
            "idempotency_key": "smoke-wf-1",
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "SUCCEEDED"
    assert body["completed_steps"] == ["receive", "validate", "process", "verify", "complete"]

    paused = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "smoke-user",
            "category": "knowledge-query",
            "payload": {"question": "pause check"},
            "pause_after_step": "validate",
        },
    )
    assert paused.status_code == 200, paused.text
    p_body = paused.json()
    assert p_body["status"] == "PAUSED"
    exec_id = p_body["execution_id"]
    resumed = client.post(f"/executions/{exec_id}/resume", json={"clear_pause": True})
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "SUCCEEDED"
    print("Phase 03 smoke test passed: SUCCEEDED and PAUSED->RESUMED->SUCCEEDED")
'

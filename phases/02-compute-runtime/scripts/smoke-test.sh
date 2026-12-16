#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_runtime_app

app = create_runtime_app()
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    task = client.post(
        "/tasks/execute",
        json={"tenant_id": "acme-fin", "actor_id": "smoke-user", "category": "knowledge-query", "payload": {"q": "ping"}},
    )
    assert task.status_code == 200, task.text
    status = client.get("/runtime/status")
    assert status.status_code == 200
    print("Phase 02 smoke test passed:", task.json()["status"], "completed=", status.json()["completed_tasks"])
'

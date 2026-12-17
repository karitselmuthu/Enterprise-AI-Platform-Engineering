#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_messaging_app

app = create_messaging_app()
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200

    pub = client.post(
        "/messages/publish",
        json={
            "tenant_id": "acme-fin",
            "event_type": "workflow.task.dispatched",
            "idempotency_key": "smoke-dup-001",
            "payload": {"task": "notify"},
            "duplicate_count": 3,
        },
    )
    assert pub.status_code == 202, pub.text
    assert pub.json()["enqueued_count"] == 3

    cons = client.post("/messages/consume", json={"max_messages": 10})
    assert cons.status_code == 200, cons.text
    body = cons.json()
    assert body["received"] == 3
    assert body["total_business_outcomes"] == 1
    assert client.get("/metrics").json()["duplicates_prevented"] == 2
    print("Phase 05 smoke test passed: 3 deliveries -> 1 business outcome (2 duplicates skipped)")
'

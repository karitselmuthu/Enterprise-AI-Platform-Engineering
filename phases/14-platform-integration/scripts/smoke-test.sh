#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_integration_app

with TestClient(create_integration_app()) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").json()["layers"] == 13
    res = client.post(
        "/platform/execute",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "platform-analyst-01",
            "role": "analyst",
            "goal": "Check ticket INC-1042 and compute SLA credit.",
            "prompt_text": "Verify SLA ticket INC-1042 using Gold SLA runbook.",
            "tool_name": "lookup_ticket",
            "data_classification": "internal",
            "correlation_id": "corr-gate-e-smoke",
        },
    ).json()
    assert res["status"] == "COMPLETED"
    assert len(res["layers_executed"]) == 13
    print("Phase 14 Gate E smoke test passed: 13 layers executed end-to-end")
'

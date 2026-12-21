#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_agent_app

app = create_agent_app()
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    assert len(client.get("/tools").json()) == 3

    multi = client.post(
        "/agent/runs",
        json={"tenant_id": "acme-fin", "goal": "Check ticket INC-1042 and compute SLA credit."},
    )
    assert multi.status_code == 200 and multi.json()["status"] == "COMPLETED"
    assert multi.json()["tool_calls_executed"] == 2

    paused = client.post(
        "/agent/runs",
        json={"tenant_id": "acme-fin", "goal": "Scale service inference-api to 4 replicas"},
    )
    assert paused.status_code == 200 and paused.json()["status"] == "AWAITING_APPROVAL"
    run_id = paused.json()["run_id"]

    approved = client.post(
        f"/agent/runs/{run_id}/approve",
        json={"approved": True, "reviewer_id": "oncall-lead-01"},
    )
    assert approved.status_code == 200 and approved.json()["status"] == "COMPLETED"
    assert approved.json()["tool_calls_executed"] == 1
    print("Phase 09 smoke test passed: multi-tool -> approval pause -> approved completion")
'

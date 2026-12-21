#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_finops_app

with TestClient(create_finops_app()) as client:
    assert client.get("/health").status_code == 200
    client.post("/finops/budgets", json={"tenant_id": "acme", "monthly_budget_usd": 0.1})
    rec = client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-p13-smoke",
            "tenant_id": "acme",
            "workload": "sla-agent",
            "environment": "local",
            "model_id": "reasoning-pro",
            "input_tokens": 1000,
            "output_tokens": 1500,
            "compute_seconds": 1.0,
        },
    ).json()
    assert rec["total_cost_usd"] > 0
    b = client.get("/finops/budgets/acme").json()
    assert b["status"] == "WARNING"
    print("Phase 13 smoke test passed: tag validation -> unit pricing -> budget WARNING threshold")
'

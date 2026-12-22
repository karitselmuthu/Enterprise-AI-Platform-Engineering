"""Negative tests for unauthorized ingress, unready scope, and FinOps budget blocks."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_invalid_jwt_and_finops_budget_block_release(sdlc_client: TestClient) -> None:
    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))

    # 1. Invalid JWT denied at Phase 01 ingress
    denied = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "simulate_invalid_jwt": True, "correlation_id": "corr-gate-f-neg-jwt"},
    ).json()
    assert denied["status"] == "DENIED"
    assert denied["reason_code"] == "INGRESS_UNAUTHORIZED"
    assert denied["stages_executed"] == ["triage"]

    # 2. Tighten Phase 13 budget so QA FinOps gate blocks release cleanly
    fin_client = sdlc_client.app.state.container.orchestrator.bridge.clients["13"]
    fin_client.post(
        "/finops/budgets",
        json={"tenant_id": "acme-fin", "monthly_budget_usd": 0.0001},
    )
    blocked = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "correlation_id": "corr-gate-f-budget"},
    ).json()
    assert blocked["status"] == "BLOCKED"
    assert blocked["reason_code"] == "FINOPS_BUDGET_BLOCKED"
    assert blocked["release_status"] == "BLOCKED"

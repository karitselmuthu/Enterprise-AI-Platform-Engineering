"""Failover tests confirming fail-closed behavior degrades safely without false approvals."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failover
def test_budget_backend_outage_blocks_silent_approval(prr_client: TestClient) -> None:
    req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "budgets", "fault_active": True, "source": "test-config"},
    )
    res = prr_client.post("/prr/evaluate", json=req)
    assert res.status_code == 503
    assert res.json()["detail"]["error_code"] == "GOVERNANCE_DEPENDENCY_UNAVAILABLE"

    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "budgets", "fault_active": False, "source": "test-config"},
    )
    restored = prr_client.post("/prr/evaluate", json=req)
    assert restored.status_code == 200
    assert restored.json()["verdict"] == "CONDITIONAL_APPROVAL"

"""Failure injection tests: CloudWatch/Budgets outages, IAM denial, and uncleaned sandbox."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failure_injection
def test_governance_outages_and_unclean_sandbox_fail_closed(prr_client: TestClient) -> None:
    req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))

    # 1. Unclean sandbox fault blocks verdict cleanly
    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "unclean_sandbox", "fault_active": True, "source": "test-config"},
    )
    rep = prr_client.post("/prr/evaluate", json=req).json()
    assert rep["verdict"] == "BLOCKED"
    assert rep["cleanup_verified"] is False
    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "unclean_sandbox", "fault_active": False, "source": "test-config"},
    )

    # 2. CloudWatch outage fails closed with 503
    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "cloudwatch", "fault_active": True, "source": "test-config"},
    )
    cw_down = prr_client.post("/prr/evaluate", json=req)
    assert cw_down.status_code == 503
    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "cloudwatch", "fault_active": False, "source": "test-config"},
    )

    # 3. IAM denial fails closed with 403
    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "iam_denied", "fault_active": True, "source": "test-config"},
    )
    iam_fail = prr_client.post("/prr/evaluate", json=req)
    assert iam_fail.status_code == 403
    assert iam_fail.json()["detail"]["error_code"] == "IAM_ACCESS_DENIED"
    prr_client.post(
        "/prr/faults/toggle",
        json={"target": "iam_denied", "fault_active": False, "source": "test-config"},
    )

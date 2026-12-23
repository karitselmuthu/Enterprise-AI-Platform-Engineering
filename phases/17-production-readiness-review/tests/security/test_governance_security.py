"""Security tests verifying fault-toggle locks, signoff RBAC, and audit log redaction."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.security
def test_fault_gate_rbac_and_audit_redaction(
    strict_prr_client: TestClient,
    prod_prr_client: TestClient,
    prr_client: TestClient,
) -> None:
    for client in (strict_prr_client, prod_prr_client):
        res = client.post(
            "/prr/faults/toggle",
            json={"target": "cloudwatch", "fault_active": True, "source": "test-config"},
        )
        assert res.status_code == 403
        assert res.json()["detail"]["error_code"] == "FAULT_INJECTION_DISABLED"

    req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    rep = prr_client.post("/prr/evaluate", json=req).json()

    denied_role = prr_client.post(
        "/prr/signoff",
        json={"review_id": rep["review_id"], "approver": "guest", "caller_role": "viewer"},
    )
    assert denied_role.status_code == 403
    assert denied_role.json()["detail"]["error_code"] == "SIGN_OFF_DENIED"

    adapter = prr_client.app.state.container.adapter  # type: ignore[attr-defined]
    logged = adapter.emit_audit_log(
        event_type="SEC_CHECK",
        correlation_id="corr-sec-17",
        verdict="CONDITIONAL_APPROVAL",
        details={"token": "sensitive-token-value", "owner": "sec-lead"},
    )
    assert logged["details"]["token"] == "[REDACTED]"
    assert logged["details"]["owner"] == "sec-lead"

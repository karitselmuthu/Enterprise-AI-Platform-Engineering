"""Recovery tests confirming cleanup remediation unblocks evaluation and sign-off."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.recovery
def test_recovery_after_sandbox_cleanup_allows_signoff(prr_client: TestClient) -> None:
    cases = json.loads((FIXTURES / "synthetic" / "prr-eval-cases.json").read_text("utf-8"))
    blocked = prr_client.post("/prr/evaluate", json=cases["uncleaned_sandbox"]).json()
    assert blocked["verdict"] == "BLOCKED"

    # Re-evaluate once cleanup is confirmed
    valid = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    recovered = prr_client.post("/prr/evaluate", json=valid).json()
    assert recovered["verdict"] == "CONDITIONAL_APPROVAL"
    assert recovered["cleanup_verified"] is True

    sign = prr_client.post(
        "/prr/signoff",
        json={
            "review_id": recovered["review_id"],
            "approver": "sre-lead",
            "caller_role": "prr-approver",
        },
    ).json()
    assert sign["signed_off"] is True

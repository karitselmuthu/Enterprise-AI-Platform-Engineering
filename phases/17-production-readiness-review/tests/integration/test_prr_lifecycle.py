"""Integration test validating full PRR evaluate -> signoff -> CloudWatch audit trail."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_prr_evaluate_and_conditional_signoff_records_audit(prr_client: TestClient) -> None:
    assert prr_client.get("/health").status_code == 200
    ready = prr_client.get("/ready").json()
    assert ready["status"] == "ready"
    assert ready["budget_limit_usd"] == 15.0

    req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    ev = prr_client.post("/prr/evaluate", json=req)
    assert ev.status_code == 200
    report = ev.json()
    assert ev.headers["X-Correlation-ID"] == report["correlation_id"]
    assert report["verdict"] == "CONDITIONAL_APPROVAL"

    sign = prr_client.post(
        "/prr/signoff",
        json={
            "review_id": report["review_id"],
            "approver": "arch-lead-01",
            "caller_role": "prr-approver",
            "notes": "Sandbox sign-off recorded with PRR-01..03 tracked",
        },
    ).json()
    assert sign["signed_off"] is True
    assert sign["signed_off_by"] == "arch-lead-01"

    audit = prr_client.get("/prr/audit/logs").json()
    assert audit["log_count"] >= 2
    assert audit["metric_count"] >= 1

"""Integration tests for Phase 10 security API lifecycle and audit correlation."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


def test_end_to_end_policy_guardrails_secrets_and_audit(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "healthy"
    assert client.get("/ready").json()["status"] == "ready"

    valid_reqs = json.loads((FIXTURES_DIR / "valid" / "policy-requests.json").read_text("utf-8"))
    for req in valid_reqs:
        resp = client.post(
            "/policies/evaluate",
            json=req,
            headers={"X-Correlation-Id": "corr-p10-int-1"},
        )
        assert resp.status_code == 200
        assert resp.json()["allowed"] is True
        assert resp.headers["x-correlation-id"] == "corr-p10-int-1"

    secret_resp = client.post(
        "/secrets/read",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "operator-01",
            "role": "operator",
            "secret_name": "/eaipe/phase10/service-token",
            "data_classification": "internal",
        },
        headers={"X-Correlation-Id": "corr-p10-sec-1"},
    )
    assert secret_resp.status_code == 200
    body = secret_resp.json()
    assert body["allowed"] is True
    assert body["kms_key_alias"] == "alias/eaipe-phase10-cmk"
    assert "eaipe_sec_demo" not in body["masked_value"]

    audit = client.get("/audit/logs").json()
    assert audit["count"] >= 3
    serialized_audit = json.dumps(audit)
    assert "eaipe_sec_demo_service_9842" not in serialized_audit

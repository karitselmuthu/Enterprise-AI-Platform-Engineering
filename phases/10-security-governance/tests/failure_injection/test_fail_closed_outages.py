"""Failure-injection tests verifying fail-closed 503 behavior on security outages."""

from fastapi.testclient import TestClient


def test_policy_and_secrets_outages_fail_closed_with_503(client: TestClient) -> None:
    toggle_policy = client.post("/admin/toggle-outage", json={"policy_outage": True})
    assert toggle_policy.status_code == 200 and toggle_policy.json()["policy_outage"] is True
    assert client.get("/ready").json()["status"] == "degraded"

    blocked = client.post(
        "/policies/evaluate",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "admin-01",
            "role": "admin",
            "action": "evaluate",
            "data_classification": "public",
        },
    )
    assert blocked.status_code == 503
    assert blocked.json()["detail"]["error_code"] == "POLICY_ENGINE_UNAVAILABLE"

    client.post("/admin/toggle-outage", json={"policy_outage": False, "secrets_outage": True})
    sec_down = client.post(
        "/secrets/read",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "admin-01",
            "role": "admin",
            "secret_name": "/eaipe/phase10/service-token",
            "data_classification": "restricted",
        },
    )
    assert sec_down.status_code == 503
    assert sec_down.json()["detail"]["error_code"] == "SECRETS_BACKEND_UNAVAILABLE"

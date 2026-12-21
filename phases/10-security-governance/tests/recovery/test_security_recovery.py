"""Recovery validation tests confirming restoration after policy or secrets outages."""

from fastapi.testclient import TestClient


def test_recovery_after_policy_and_secrets_restoration(client: TestClient) -> None:
    client.post("/admin/toggle-outage", json={"policy_outage": True, "secrets_outage": True})
    assert client.get("/ready").json()["status"] == "degraded"

    client.post("/admin/toggle-outage", json={"policy_outage": False, "secrets_outage": False})
    assert client.get("/ready").json()["status"] == "ready"

    ok = client.post(
        "/secrets/read",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "operator-01",
            "role": "operator",
            "secret_name": "/eaipe/phase10/service-token",
            "data_classification": "internal",
        },
    )
    assert ok.status_code == 200
    assert ok.json()["allowed"] is True

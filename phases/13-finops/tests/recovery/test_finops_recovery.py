"""Recovery tests confirming cost attribution resumes after billing collector restoration."""

from fastapi.testclient import TestClient


def test_cost_recording_resumes_after_outage_cleared(client: TestClient) -> None:
    client.post("/finops/admin/toggle-outage", json={"outage": True})
    client.post("/finops/admin/toggle-outage", json={"outage": False})
    assert client.get("/ready").json()["status"] == "ready"

    resp = client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-recovered",
            "tenant_id": "acme-fin",
            "workload": "qa",
            "environment": "local",
            "model_id": "fast-lite",
            "input_tokens": 1000,
            "output_tokens": 1000,
        },
    )
    assert resp.status_code == 200 and resp.json()["total_cost_usd"] > 0

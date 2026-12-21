"""Failure-injection tests verifying FinOps backend outage handling."""

from fastapi.testclient import TestClient


def test_finops_collector_outage_returns_503(client: TestClient) -> None:
    client.post("/finops/admin/toggle-outage", json={"outage": True})
    assert client.get("/ready").json()["status"] == "degraded"

    resp = client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-outage",
            "tenant_id": "acme-fin",
            "workload": "qa",
            "environment": "local",
            "model_id": "fast-lite",
            "input_tokens": 100,
            "output_tokens": 100,
        },
    )
    assert resp.status_code == 503
    assert resp.json()["detail"]["error_code"] == "FINOPS_BACKEND_UNAVAILABLE"

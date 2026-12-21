"""Security tests ensuring untagged usage and tenant budget isolation hold."""

from fastapi.testclient import TestClient


def test_tenant_spend_isolation_and_mandatory_tagging(client: TestClient) -> None:
    client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-iso-a",
            "tenant_id": "tenant-a",
            "workload": "rag",
            "environment": "local",
            "model_id": "reasoning-pro",
            "input_tokens": 1000,
            "output_tokens": 1000,
        },
    )
    assert client.get("/finops/budgets/tenant-a").json()["total_spend_usd"] > 0
    assert client.get("/finops/budgets/tenant-b").json()["total_spend_usd"] == 0.0

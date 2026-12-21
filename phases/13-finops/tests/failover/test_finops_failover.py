"""Failover tests verifying budget evaluations stay readable when collector writes pause."""

from fastapi.testclient import TestClient


def test_budget_read_and_evaluation_remain_available_during_write_outage(
    client: TestClient,
) -> None:
    client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-pre-outage",
            "tenant_id": "acme-fin",
            "workload": "qa",
            "environment": "local",
            "model_id": "fast-lite",
            "input_tokens": 1000,
            "output_tokens": 1000,
        },
    )
    client.post("/finops/admin/toggle-outage", json={"outage": True})
    budget = client.get("/finops/budgets/acme-fin")
    assert budget.status_code == 200
    assert budget.json()["total_spend_usd"] > 0

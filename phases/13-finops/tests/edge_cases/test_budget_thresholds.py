"""Edge-case tests for exact 80% warning boundary and over-budget downgrade hints."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_exact_budget_warning_and_exceeded_thresholds(client: TestClient) -> None:
    client.post("/finops/budgets", json={"tenant_id": "edge-tenant", "monthly_budget_usd": 0.01})
    # balanced-std: 1000 in (0.0015) + 1500 out (0.00675) = 0.00825 USD -> 82.5% (>= 80% -> WARNING)
    client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-warn",
            "tenant_id": "edge-tenant",
            "workload": "qa",
            "environment": "local",
            "model_id": "balanced-std",
            "input_tokens": 1000,
            "output_tokens": 1500,
            "compute_seconds": 0.0,
        },
    )
    warn = client.get("/finops/budgets/edge-tenant").json()
    assert warn["status"] == "WARNING"
    assert "balanced-std" in warn["optimization_hint"]

    # Push above 0.01 USD -> EXCEEDED
    client.post(
        "/finops/usage",
        json={
            "correlation_id": "corr-over",
            "tenant_id": "edge-tenant",
            "workload": "qa",
            "environment": "local",
            "model_id": "balanced-std",
            "input_tokens": 1000,
            "output_tokens": 500,
            "compute_seconds": 0.0,
        },
    )
    over = client.get("/finops/budgets/edge-tenant").json()
    assert over["status"] == "EXCEEDED"
    assert "fast-lite" in over["optimization_hint"]

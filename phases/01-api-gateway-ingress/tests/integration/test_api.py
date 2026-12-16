"""Functional API integration tests exercising all Phase 01 endpoints and valid fixtures."""

import pytest


@pytest.mark.integration
def test_health_and_ready_endpoints(client) -> None:
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["endpoints"]["docs"] == "/docs"

    health = client.get("/health", headers={"X-Correlation-ID": "corr-health-01"})
    assert health.status_code == 200
    assert health.headers["X-Correlation-ID"] == "corr-health-01"
    assert health.json()["status"] == "ok"

    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert "X-Correlation-ID" in ready.headers


@pytest.mark.integration
def test_validate_endpoint_does_not_dispatch_to_backend(client, gateway_app, make_token) -> None:
    token = make_token(role="analyst", tenant_id="acme-fin")
    resp = client.post(
        "/api/v1/requests/validate",
        headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-val-01"},
        json={
            "tenant_id": "acme-fin",
            "actor_id": "analyst-01",
            "category": "knowledge-query",
            "payload": {"question": "What is the gateway SLA?"},
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "validated"
    assert body["correlation_id"] == "corr-val-01"
    assert gateway_app.state.container.primary_backend.calls == 0


@pytest.mark.integration
def test_valid_synthetic_dataset_requests_accepted(
    client, gateway_app, make_token, load_jsonl
) -> None:
    # Increase limiter cleanly so all 100 valid fixture records can run in one session
    gateway_app.state.container.rate_limiter.requests_per_window = 500
    rows = load_jsonl("valid/requests.jsonl")
    assert len(rows) == 100

    for row in rows:
        body = row["body"]
        token = make_token(
            subject=body["actor_id"],
            tenant_id=body["tenant_id"],
            role=row["role"],
        )
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json=body,
        )
        assert resp.status_code == 202, f"Failed row {row['id']}: {resp.text}"
        assert resp.json()["status"] == "accepted"

    assert gateway_app.state.container.primary_backend.calls == 100

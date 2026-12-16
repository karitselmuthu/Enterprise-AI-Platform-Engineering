"""Integration tests for gateway-to-backend routing, Lambda adapter, and metrics."""

import json

import pytest
from handlers.lambda_handler import lambda_handler


@pytest.mark.integration
def test_lambda_proxy_adapter_handles_v1_and_v2_events(gateway_app, make_token) -> None:
    health_event = {"httpMethod": "GET", "path": "/health", "headers": {}}
    health_res = lambda_handler(health_event, app=gateway_app)
    assert health_res["statusCode"] == 200
    assert json.loads(health_res["body"])["status"] == "ok"

    token = make_token(role="engineer", tenant_id="acme-eng")
    v2_event = {
        "requestContext": {"http": {"method": "POST", "path": "/api/v1/requests"}},
        "rawPath": "/api/v1/requests",
        "headers": {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        "body": json.dumps(
            {
                "tenant_id": "acme-eng",
                "actor_id": "sre-01",
                "category": "incident-triage",
                "payload": {"severity": "sev2"},
            }
        ),
    }
    post_res = lambda_handler(v2_event, app=gateway_app)
    assert post_res["statusCode"] == 202
    assert json.loads(post_res["body"])["data"]["backend"] == "primary-backend"


@pytest.mark.integration
def test_metrics_endpoint_records_outcomes_and_latencies(client, make_token) -> None:
    user_token = make_token(role="analyst", tenant_id="acme-fin")
    admin_token = make_token(
        subject="ops-admin", role="admin", tenant_id="acme-plat", scopes=["metrics:read"]
    )

    client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "tenant_id": "acme-fin",
            "actor_id": "analyst-01",
            "category": "knowledge-query",
            "payload": {"question": "ping"},
        },
    )
    metrics_resp = client.get("/metrics", headers={"Authorization": f"Bearer {admin_token}"})
    assert metrics_resp.status_code == 200
    snap = metrics_resp.json()
    assert snap["total_requests"] >= 1
    assert "POST /api/v1/requests" in snap["route_counts"]
    assert snap["p95_latency_ms"] >= 0.0

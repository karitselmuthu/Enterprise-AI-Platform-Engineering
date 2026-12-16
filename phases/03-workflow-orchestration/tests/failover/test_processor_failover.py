"""Failover tests when primary task processor is unavailable."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failover
def test_process_step_fails_over_to_standby_worker(client: TestClient) -> None:
    resp = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "failover-user",
            "category": "knowledge-query",
            "payload": {"q": "failover"},
            "simulate_primary_unavailable": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "SUCCEEDED"
    assert body["failover_used"] is True
    assert body["step_outputs"]["process"]["processor"] == "standby-worker"
    assert body["step_outputs"]["verify"]["processor"] == "standby-worker"

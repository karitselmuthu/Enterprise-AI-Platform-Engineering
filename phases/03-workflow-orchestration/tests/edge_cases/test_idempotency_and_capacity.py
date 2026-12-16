"""Edge-case tests for idempotency deduplication and active capacity caps."""

import pytest
from application.main import create_workflow_app
from config.settings import load_workflow_settings
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_idempotency_key_returns_existing_execution_without_rerunning(
    client: TestClient,
) -> None:
    req = {
        "tenant_id": "acme-fin",
        "actor_id": "edge-user",
        "category": "access-request",
        "payload": {"resource": "vault"},
        "idempotency_key": "idem-xyz-001",
    }
    first = client.post("/executions", json=req)
    second = client.post("/executions", json=req)
    assert first.status_code == 200 and second.status_code == 200
    assert first.json()["execution_id"] == second.json()["execution_id"]
    assert first.json()["deduplicated"] is False
    assert second.json()["deduplicated"] is True
    assert client.get("/metrics").json()["total_executions"] == 1


@pytest.mark.edge_case
def test_max_active_executions_cap_blocks_excess_with_503() -> None:
    cfg = load_workflow_settings(env_overrides={"WORKFLOW_MAX_ACTIVE_EXECUTIONS": "1"})
    capped_client = TestClient(create_workflow_app(cfg))
    p1 = capped_client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "u1",
            "category": "knowledge-query",
            "payload": {"q": "hold"},
            "pause_after_step": "validate",
        },
    )
    assert p1.status_code == 200
    p2 = capped_client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "u1",
            "category": "knowledge-query",
            "payload": {"q": "overflow"},
        },
    )
    assert p2.status_code == 503
    assert p2.json()["error_code"] == "CAPACITY_EXCEEDED"

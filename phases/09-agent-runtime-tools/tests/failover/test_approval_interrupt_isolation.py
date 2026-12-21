"""Failover tests verifying high-risk approval pause isolates consequential side effects."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failover
def test_interrupted_paused_run_preserves_state_without_executing_scale(
    client: TestClient,
) -> None:
    paused = client.post(
        "/agent/runs",
        json={"tenant_id": "acme-fin", "goal": "Scale service inference-api to 6 replicas"},
    ).json()
    assert paused["status"] == "AWAITING_APPROVAL"
    assert paused["tool_calls_executed"] == 0

    interrupted = client.post(f"/agent/runs/{paused['run_id']}/interrupt").json()
    assert interrupted["status"] == "INTERRUPTED"
    assert interrupted["tool_calls_executed"] == 0
    assert interrupted["pending_action"]["tool_name"] == "scale_service_replicas"

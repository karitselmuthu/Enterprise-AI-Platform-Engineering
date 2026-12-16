"""Recovery tests for pause/resume, interrupt recovery, and cancellation."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_pause_and_resume_executes_each_step_once_without_skipping(
    client: TestClient,
) -> None:
    paused = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "rec-user",
            "category": "deployment-approval",
            "payload": {"release": "v0.3.0"},
            "pause_after_step": "validate",
        },
    )
    assert paused.status_code == 200
    p_body = paused.json()
    assert p_body["status"] == "PAUSED"
    assert p_body["completed_steps"] == ["receive", "validate"]
    assert p_body["next_step_index"] == 2

    exec_id = p_body["execution_id"]
    resumed = client.post(f"/executions/{exec_id}/resume", json={"clear_pause": True})
    assert resumed.status_code == 200
    r_body = resumed.json()
    assert r_body["status"] == "SUCCEEDED"
    assert r_body["completed_steps"] == ["receive", "validate", "process", "verify", "complete"]

    step_starts = [
        ev["step"] for ev in r_body["history"] if ev["event_type"] == "STEP_STARTED"
    ]
    assert step_starts == ["receive", "validate", "process", "verify", "complete"]


@pytest.mark.recovery
def test_interrupt_and_resume_plus_cancel_path(client: TestClient) -> None:
    paused = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "rec-user",
            "category": "knowledge-query",
            "payload": {"q": "interrupt test"},
            "pause_after_step": "receive",
        },
    )
    exec_id = paused.json()["execution_id"]
    interrupted = client.post(f"/executions/{exec_id}/interrupt")
    assert interrupted.status_code == 200
    assert interrupted.json()["status"] == "INTERRUPTED"

    resumed = client.post(f"/executions/{exec_id}/resume", json={"clear_pause": True})
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "SUCCEEDED"

    paused2 = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "rec-user",
            "category": "knowledge-query",
            "payload": {"q": "cancel test"},
            "pause_after_step": "validate",
        },
    ).json()
    cancelled = client.post(f"/executions/{paused2['execution_id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    assert client.post(f"/executions/{paused2['execution_id']}/resume").status_code == 409

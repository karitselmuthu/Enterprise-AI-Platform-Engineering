"""Failure injection tests for liveness faults and task execution timeouts."""

import pytest
from application.main import create_runtime_app
from config.settings import load_runtime_settings
from fastapi.testclient import TestClient


@pytest.mark.failure_injection
def test_liveness_fault_marks_health_and_ready_503(client, runtime_app) -> None:
    runtime_app.state.runtime.lifecycle.mark_unhealthy("injected_deadlock")
    assert client.get("/health").status_code == 503
    assert client.get("/ready").status_code == 503

    res = client.post(
        "/tasks/execute",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "u1",
            "category": "knowledge-query",
            "payload": {},
        },
    )
    assert res.status_code == 503


@pytest.mark.failure_injection
def test_task_timeout_returns_504_and_frees_slot() -> None:
    settings = load_runtime_settings(env_overrides={"RUNTIME_TASK_TIMEOUT_SECONDS": "0.02"})
    app = create_runtime_app(settings=settings)
    with TestClient(app) as client:
        res = client.post(
            "/tasks/execute",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {},
                "simulated_duration_seconds": 0.2,
            },
        )
        assert res.status_code == 504
        assert res.json()["error_code"] == "TASK_TIMEOUT"
        assert app.state.runtime.lifecycle.in_flight == 0

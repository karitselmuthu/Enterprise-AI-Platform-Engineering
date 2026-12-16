"""Failover tests simulating ECS task replacement when primary instance fails."""

import pytest
from application.main import create_runtime_app
from fastapi.testclient import TestClient


@pytest.mark.failover
def test_task_replacement_restores_capacity_on_standby_instance(runtime_settings) -> None:
    primary_app = create_runtime_app(settings=runtime_settings, instance_id="ecs-task-01")
    standby_app = create_runtime_app(settings=runtime_settings, instance_id="ecs-task-02")

    with TestClient(primary_app) as primary, TestClient(standby_app) as standby:
        # Primary fails health check -> orchestrator routes to replacement task
        primary_app.state.runtime.lifecycle.mark_unhealthy("container_crash")
        assert primary.get("/ready").status_code == 503
        assert standby.get("/ready").status_code == 200

        res = standby.post(
            "/tasks/execute",
            json={
                "tenant_id": "acme-eng",
                "actor_id": "sre-01",
                "category": "incident-triage",
                "payload": {"severity": "sev1"},
            },
        )
        assert res.status_code == 200
        assert res.json()["instance_id"] == "ecs-task-02"

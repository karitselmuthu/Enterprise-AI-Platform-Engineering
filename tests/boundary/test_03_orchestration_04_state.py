"""Boundary integration tests: 03 Workflow Orchestration + 04 State and Agent Memory (B-03)."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_paused_workflow_saves_state_restarts_and_resumes_from_checkpoint(
    phase_loader, tmp_path: Path
) -> None:
    p3 = phase_loader(
        "03-workflow-orchestration",
        {
            "application.models": ["StartExecutionRequest"],
            "application.router": ["create_workflow_router"],
            "config.settings": ["load_workflow_settings"],
            "handlers.orchestrator": ["WorkflowOrchestrator"],
            "handlers.state_store": ["ExecutionStore"],
            "handlers.task_handlers": ["TaskHandlerRegistry"],
        },
    )
    p4 = phase_loader(
        "04-state-agent-memory",
        {
            "application.main": ["create_state_app"],
            "config.settings": ["load_state_settings"],
        },
    )

    state_cfg = p4["load_state_settings"](
        env_overrides={
            "STATE_DB_PATH": str(tmp_path / "b03-primary.db"),
            "STATE_STANDBY_DB_PATH": str(tmp_path / "b03-standby.db"),
        }
    )
    wf_cfg = p3["load_workflow_settings"](env_overrides={"WORKFLOW_RETRY_DELAY_SECONDS": "0.0"})

    with TestClient(p4["create_state_app"](state_cfg)) as state_client:
        # Orchestrator instance 1: start workflow and pause after 'validate'
        store1 = p3["ExecutionStore"](max_active_executions=wf_cfg.max_active_executions)
        handlers1 = p3["TaskHandlerRegistry"](failover_enabled=wf_cfg.failover_enabled)
        orch1 = p3["WorkflowOrchestrator"](wf_cfg, store1, handlers1)
        wf_app1 = FastAPI()
        wf_app1.include_router(p3["create_workflow_router"](wf_cfg, store1, handlers1, orch1))
        wf_client1 = TestClient(wf_app1)

        paused = wf_client1.post(
            "/executions",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "b03-user",
                "category": "deployment-approval",
                "payload": {"release": "v0.4.0"},
                "pause_after_step": "validate",
            },
        )
        assert paused.status_code == 200
        p_body = paused.json()
        exec_id = p_body["execution_id"]
        assert p_body["status"] == "PAUSED"
        assert p_body["completed_steps"] == ["receive", "validate"]
        assert p_body["next_step_index"] == 2

        # Persist checkpoint to Phase 04 Durable State (expected_version=0)
        saved = state_client.put(
            f"/state/acme-fin/{exec_id}",
            headers={"X-Tenant-ID": "acme-fin"},
            json={"data": p_body, "expected_version": 0, "ttl_seconds": 3600},
        )
        assert saved.status_code == 200
        assert saved.json()["version"] == 1

    # Simulate full service restart for BOTH Phase 04 & Phase 03
    with TestClient(p4["create_state_app"](state_cfg)) as state_client2:
        loaded = state_client2.get(
            f"/state/acme-fin/{exec_id}",
            headers={"X-Tenant-ID": "acme-fin"},
        )
        assert loaded.status_code == 200
        ckpt = loaded.json()["data"]
        assert ckpt["next_step_index"] == 2

        # Brand-new Phase 03 orchestrator instance recovers checkpoint from Phase 04
        store2 = p3["ExecutionStore"](max_active_executions=wf_cfg.max_active_executions)
        req_obj = p3["StartExecutionRequest"](
            execution_id=ckpt["execution_id"],
            tenant_id=ckpt["tenant_id"],
            actor_id=ckpt["actor_id"],
            category=ckpt["category"],
            payload={"release": "v0.4.0"},
        )
        stored = store2.create(req_obj)
        stored.detail.status = "PAUSED"
        stored.detail.completed_steps = list(ckpt["completed_steps"])
        stored.detail.step_outputs = dict(ckpt["step_outputs"])
        stored.detail.next_step_index = int(ckpt["next_step_index"])

        handlers2 = p3["TaskHandlerRegistry"](failover_enabled=wf_cfg.failover_enabled)
        orch2 = p3["WorkflowOrchestrator"](wf_cfg, store2, handlers2)
        wf_app2 = FastAPI()
        wf_app2.include_router(p3["create_workflow_router"](wf_cfg, store2, handlers2, orch2))
        wf_client2 = TestClient(wf_app2)

        resumed = wf_client2.post(f"/executions/{exec_id}/resume", json={"clear_pause": True})
        assert resumed.status_code == 200
        r_body = resumed.json()
        assert r_body["status"] == "SUCCEEDED"
        assert r_body["completed_steps"] == [
            "receive",
            "validate",
            "process",
            "verify",
            "complete",
        ]
        # Only remaining steps executed after restart/resume (never repeated receive/validate)
        restarted_steps = [
            ev["step"] for ev in r_body["history"] if ev["event_type"] == "STEP_STARTED"
        ]
        assert restarted_steps == ["process", "verify", "complete"]

        # Persist final checkpoint cleanly with optimistic concurrency (expected_version=1 -> v2)
        final_save = state_client2.put(
            f"/state/acme-fin/{exec_id}",
            headers={"X-Tenant-ID": "acme-fin"},
            json={"data": r_body, "expected_version": 1},
        )
        assert final_save.status_code == 200
        assert final_save.json()["version"] == 2

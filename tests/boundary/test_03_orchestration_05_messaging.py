"""Boundary integration tests: 03 Workflow Orchestration + 05 Messaging and Events (B-04)."""

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_workflow_publishes_worker_message_and_duplicates_produce_one_outcome(
    phase_loader,
    tmp_path: Path,
) -> None:
    p3 = phase_loader(
        "03-workflow-orchestration",
        {
            "application.router": ["create_workflow_router"],
            "config.settings": ["load_workflow_settings"],
            "handlers.orchestrator": ["WorkflowOrchestrator"],
            "handlers.state_store": ["ExecutionStore"],
            "handlers.task_handlers": ["TaskHandlerRegistry"],
        },
    )
    p5 = phase_loader(
        "05-messaging-events",
        {
            "application.main": ["create_messaging_app"],
            "config.settings": ["load_messaging_settings"],
        },
    )

    business_side_effects: list[str] = []

    def _worker_side_effect(envelope: Any) -> dict[str, Any]:
        business_side_effects.append(envelope.idempotency_key)
        return {"dispatched": envelope.idempotency_key, "count": len(business_side_effects)}

    msg_app = p5["create_messaging_app"](
        settings=p5["load_messaging_settings"](
            env_overrides={"MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "b04-idem.db")}
        ),
        side_effect_callback=_worker_side_effect,
    )
    msg_client = TestClient(msg_app)

    wf_settings = p3["load_workflow_settings"](
        env_overrides={"WORKFLOW_RETRY_DELAY_SECONDS": "0.0"}
    )
    store = p3["ExecutionStore"](max_active_executions=wf_settings.max_active_executions)

    def _dispatch_via_messaging(stored: Any, timeout_seconds: float) -> dict[str, Any]:
        del timeout_seconds
        req = stored.request
        exec_id = stored.detail.execution_id
        # Workflow publishes message and simulates duplicate delivery (3 copies)
        pub = msg_client.post(
            "/messages/publish",
            json={
                "tenant_id": req.tenant_id,
                "event_type": "workflow.task.dispatched",
                "idempotency_key": f"wf-msg-{exec_id}",
                "payload": req.payload,
                "duplicate_count": 3,
                "simulate_transient_failures": stored.remaining_transient_failures,
            },
        )
        assert pub.status_code == 202
        cons = msg_client.post("/messages/consume", json={"max_messages": 10}).json()
        # Drain any queued transient retries
        while msg_client.get("/metrics").json()["ready_depth"] > 0:
            msg_client.post("/messages/consume", json={"max_messages": 10})
        return {
            "processed": True,
            "processor": "05-messaging-worker",
            "failover_used": False,
            "enqueued": pub.json()["enqueued_count"],
            "consumed_first_poll": cons["received"],
            "summary": f"Published and consumed idempotently for {exec_id}",
        }

    handlers = p3["TaskHandlerRegistry"](
        failover_enabled=wf_settings.failover_enabled,
        process_executor=_dispatch_via_messaging,
    )
    orchestrator = p3["WorkflowOrchestrator"](wf_settings, store, handlers)
    wf_app = FastAPI()
    wf_app.include_router(p3["create_workflow_router"](wf_settings, store, handlers, orchestrator))
    wf_client = TestClient(wf_app)

    res = wf_client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "b04-user",
            "category": "knowledge-query",
            "payload": {"question": "verify duplicate suppression"},
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "SUCCEEDED"
    assert body["step_outputs"]["process"]["enqueued"] == 3
    assert len(business_side_effects) == 1
    metrics = msg_client.get("/metrics").json()
    assert metrics["business_outcomes_applied"] == 1
    assert metrics["duplicates_prevented"] == 2

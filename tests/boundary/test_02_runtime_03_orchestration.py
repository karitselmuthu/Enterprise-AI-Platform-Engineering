"""Boundary integration tests: 02 Compute Runtime + 03 Workflow Orchestration."""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_workflow_starts_runtime_task_and_handles_failure_and_timeout(phase_loader) -> None:
    p2 = phase_loader(
        "02-compute-runtime",
        {
            "application.main": ["create_runtime_app"],
            "config.settings": ["load_runtime_settings"],
        },
    )
    p3 = phase_loader(
        "03-workflow-orchestration",
        {
            "application.router": ["create_workflow_router"],
            "config.settings": ["load_workflow_settings"],
            "handlers.orchestrator": ["WorkflowOrchestrator"],
            "handlers.state_store": ["ExecutionStore"],
            "handlers.task_handlers": [
                "PermanentTaskError",
                "StepTimeoutError",
                "TaskHandlerRegistry",
                "TransientTaskError",
            ],
        },
    )

    rt_settings = p2["load_runtime_settings"](
        env_overrides={"RUNTIME_TASK_TIMEOUT_SECONDS": "0.05"}
    )
    rt_app = p2["create_runtime_app"](settings=rt_settings)
    wf_settings = p3["load_workflow_settings"](
        env_overrides={"WORKFLOW_MAX_RETRIES": "2", "WORKFLOW_RETRY_DELAY_SECONDS": "0.0"}
    )

    with TestClient(rt_app) as rt_client:

        def _invoke_phase02_runtime(stored: Any, timeout_seconds: float) -> dict[str, Any]:
            del timeout_seconds
            req = stored.request
            resp = rt_client.post(
                "/tasks/execute",
                json={
                    "task_id": stored.detail.execution_id,
                    "tenant_id": req.tenant_id,
                    "actor_id": req.actor_id,
                    "category": req.category,
                    "payload": req.payload,
                    "simulated_duration_seconds": stored.step_delay_seconds,
                },
            )
            if resp.status_code == 504:
                raise p3["StepTimeoutError"](resp.json()["message"])
            if resp.status_code == 503:
                raise p3["TransientTaskError"](resp.json()["message"])
            if resp.status_code >= 400:
                raise p3["PermanentTaskError"](resp.text)
            body = resp.json()
            return {
                "processed": True,
                "processor": f"02-compute-runtime:{body['instance_id']}",
                "failover_used": False,
                "summary": f"Runtime executed task {body['task_id']}",
            }

        store = p3["ExecutionStore"](max_active_executions=wf_settings.max_active_executions)
        handlers = p3["TaskHandlerRegistry"](
            failover_enabled=wf_settings.failover_enabled,
            process_executor=_invoke_phase02_runtime,
        )
        orchestrator = p3["WorkflowOrchestrator"](wf_settings, store, handlers)

        wf_app = FastAPI()
        wf_app.include_router(
            p3["create_workflow_router"](wf_settings, store, handlers, orchestrator)
        )
        wf_client = TestClient(wf_app)

        # 1. Normal workflow execution dispatches ProcessTask to Phase 02 Runtime
        ok = wf_client.post(
            "/executions",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "boundary-wf",
                "category": "knowledge-query",
                "payload": {"question": "cross-phase runtime task"},
                "simulate_step_delay_seconds": 0.0,
            },
        )
        assert ok.status_code == 200, ok.text
        ok_body = ok.json()
        assert ok_body["status"] == "SUCCEEDED"
        assert ok_body["step_outputs"]["process"]["processor"].startswith("02-compute-runtime:")
        assert rt_client.get("/runtime/status").json()["completed_tasks"] == 1

        # 2. Timeout in Phase 02 Runtime (0.2s > 0.05s budget) routes Phase 03 cleanly to TIMED_OUT
        timed_out = wf_client.post(
            "/executions",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "boundary-wf",
                "category": "knowledge-query",
                "payload": {"question": "slow task"},
                "simulate_step_delay_seconds": 0.2,
            },
        )
        assert timed_out.status_code == 504
        to_body = timed_out.json()
        assert to_body["status"] == "TIMED_OUT"
        assert to_body["error_code"] == "STEP_TIMEOUT"
        rt_status = rt_client.get("/runtime/status").json()
        assert rt_status["failed_tasks"] == 1
        assert rt_status["in_flight_tasks"] == 0

        # 3. Drained/stopped Phase 02 Runtime (503) triggers Phase 03 bounded retries -> FAILED
        assert rt_client.post("/runtime/drain").status_code == 200
        failed = wf_client.post(
            "/executions",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "boundary-wf",
                "category": "knowledge-query",
                "payload": {"question": "after runtime drain"},
            },
        )
        assert failed.status_code == 502
        fail_body = failed.json()
        assert fail_body["status"] == "FAILED"
        assert fail_body["error_code"] == "RETRIES_EXHAUSTED"
        assert fail_body["retry_counts"]["process"] == 2

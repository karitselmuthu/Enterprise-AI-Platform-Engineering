"""Gate A integration test: 01 API Gateway -> 03 Workflow Orchestration -> 02 Compute Runtime."""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_gate_a_end_to_end_request_execution_01_02_03(phase_loader) -> None:
    p1 = phase_loader(
        "01-api-gateway-ingress",
        {
            "application.main": ["create_app"],
            "config.settings": ["load_settings"],
            "handlers.authentication": ["issue_jwt"],
            "handlers.error_handler": ["BackendTimeoutError", "BackendUnavailableError"],
        },
    )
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

    rt_settings = p2["load_runtime_settings"](env_overrides={"RUNTIME_TASK_TIMEOUT_SECONDS": "1.0"})
    rt_app = p2["create_runtime_app"](settings=rt_settings)
    wf_settings = p3["load_workflow_settings"](
        env_overrides={"WORKFLOW_RETRY_DELAY_SECONDS": "0.0"}
    )

    with TestClient(rt_app) as rt_client:

        def _run_on_phase02(stored: Any, timeout_seconds: float) -> dict[str, Any]:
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
                "summary": f"Completed runtime task {body['task_id']}",
            }

        wf_store = p3["ExecutionStore"](max_active_executions=wf_settings.max_active_executions)
        wf_handlers = p3["TaskHandlerRegistry"](
            failover_enabled=wf_settings.failover_enabled,
            process_executor=_run_on_phase02,
        )
        orchestrator = p3["WorkflowOrchestrator"](wf_settings, wf_store, wf_handlers)
        wf_app = FastAPI()
        wf_app.include_router(
            p3["create_workflow_router"](wf_settings, wf_store, wf_handlers, orchestrator)
        )
        wf_client = TestClient(wf_app)

        class _OrchestratedBackendAdapter:
            def __init__(self) -> None:
                self.available = True
                self.calls = 0

            def process(self, request: Any, timeout_seconds: float) -> dict[str, Any]:
                del timeout_seconds
                self.calls += 1
                resp = wf_client.post(
                    "/executions",
                    json={
                        "tenant_id": request.tenant_id,
                        "actor_id": request.actor_id,
                        "category": request.category,
                        "payload": request.payload,
                        "idempotency_key": f"gate-a-{request.request_id}",
                    },
                )
                if resp.status_code == 504:
                    raise p1["BackendTimeoutError"]("Workflow timed out executing runtime task")
                if resp.status_code >= 500:
                    raise p1["BackendUnavailableError"]("Workflow orchestration unavailable")
                assert resp.status_code == 200, resp.text
                body = resp.json()
                return {
                    "backend": "03-workflow-orchestration",
                    "execution_id": body["execution_id"],
                    "workflow_status": body["status"],
                    "completed_steps": body["completed_steps"],
                    "runtime_processor": body["step_outputs"]["process"]["processor"],
                }

        gw_settings = p1["load_settings"]()
        gw_app = p1["create_app"](
            settings=gw_settings,
            primary_backend=_OrchestratedBackendAdapter(),
        )
        gw_client = TestClient(gw_app)
        token = p1["issue_jwt"](
            gw_settings,
            subject="gate-a-user",
            tenant_id="acme-fin",
            role="analyst",
            scopes=["requests:submit", "requests:validate"],
        )

        # Rejected ingress never reaches orchestration (03) or compute runtime (02)
        denied = gw_client.post(
            "/api/v1/requests",
            headers={"X-Correlation-ID": "gate-a-denied"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "gate-a-user",
                "category": "knowledge-query",
                "payload": {"question": "denied"},
            },
        )
        assert denied.status_code == 401
        assert denied.headers["x-correlation-id"] == "gate-a-denied"
        assert wf_client.get("/executions").json() == []
        assert rt_client.get("/runtime/status").json()["completed_tasks"] == 0

        # Valid request flows through 01 Gateway -> 03 Orchestration -> 02 Compute Runtime
        accepted = gw_client.post(
            "/api/v1/requests",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Correlation-ID": "gate-a-ok",
            },
            json={
                "tenant_id": "acme-fin",
                "actor_id": "gate-a-user",
                "category": "knowledge-query",
                "payload": {"question": "verify Gate A"},
            },
        )
        assert accepted.status_code == 202, accepted.text
        a_body = accepted.json()
        assert accepted.headers["x-correlation-id"] == "gate-a-ok"
        assert a_body["correlation_id"] == "gate-a-ok"
        assert a_body["data"]["workflow_status"] == "SUCCEEDED"
        assert a_body["data"]["completed_steps"] == [
            "receive",
            "validate",
            "process",
            "verify",
            "complete",
        ]
        assert a_body["data"]["runtime_processor"].startswith("02-compute-runtime:")
        assert len(wf_client.get("/executions").json()) == 1
        assert rt_client.get("/runtime/status").json()["completed_tasks"] == 1

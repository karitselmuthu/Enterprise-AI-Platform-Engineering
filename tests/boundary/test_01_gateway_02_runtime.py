"""Boundary integration tests: 01 API Gateway + 02 Compute Runtime."""

from typing import Any

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_gateway_to_runtime_valid_and_rejected_requests(phase_loader) -> None:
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

    rt_settings = p2["load_runtime_settings"](env_overrides={"RUNTIME_TASK_TIMEOUT_SECONDS": "1.0"})
    rt_app = p2["create_runtime_app"](settings=rt_settings)

    with TestClient(rt_app) as rt_client:

        class _RuntimeBackendAdapter:
            def __init__(self) -> None:
                self.available = True
                self.calls = 0

            def process(self, request: Any, timeout_seconds: float) -> dict[str, Any]:
                del timeout_seconds
                self.calls += 1
                resp = rt_client.post(
                    "/tasks/execute",
                    json={
                        "task_id": request.request_id,
                        "tenant_id": request.tenant_id,
                        "actor_id": request.actor_id,
                        "category": request.category,
                        "payload": request.payload,
                        "simulated_duration_seconds": 0.0,
                    },
                )
                if resp.status_code == 503:
                    raise p1["BackendUnavailableError"](resp.json()["message"])
                if resp.status_code == 504:
                    raise p1["BackendTimeoutError"](resp.json()["message"])
                assert resp.status_code == 200, resp.text
                body = resp.json()
                return {
                    "backend": "02-compute-runtime",
                    "instance_id": body["instance_id"],
                    "task_status": body["status"],
                }

        gw_settings = p1["load_settings"]()
        gw_app = p1["create_app"](
            settings=gw_settings,
            primary_backend=_RuntimeBackendAdapter(),
        )
        gw_client = TestClient(gw_app)

        analyst_token = p1["issue_jwt"](
            gw_settings,
            subject="boundary-user",
            tenant_id="acme-fin",
            role="analyst",
            scopes=["requests:submit", "requests:validate"],
        )

        # 1. Unauthorized request (missing JWT) must never reach Phase 02 runtime
        unauth = gw_client.post(
            "/api/v1/requests",
            headers={"X-Correlation-ID": "corr-unauth-01"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "boundary-user",
                "category": "knowledge-query",
                "payload": {"question": "blocked"},
            },
        )
        assert unauth.status_code == 401
        assert unauth.headers["x-correlation-id"] == "corr-unauth-01"
        assert unauth.json()["correlation_id"] == "corr-unauth-01"
        assert unauth.json()["error_code"] == "UNAUTHORIZED"
        assert rt_client.get("/runtime/status").json()["completed_tasks"] == 0

        # 2. Invalid schema request (with valid JWT) must never reach Phase 02 runtime
        invalid = gw_client.post(
            "/api/v1/requests",
            headers={
                "Authorization": f"Bearer {analyst_token}",
                "X-Correlation-ID": "corr-invalid-02",
            },
            json={
                "tenant_id": "acme-fin",
                "actor_id": "boundary-user",
                "category": "unknown-category",
                "payload": {"question": "bad"},
            },
        )
        assert invalid.status_code == 422
        assert invalid.headers["x-correlation-id"] == "corr-invalid-02"
        assert invalid.json()["correlation_id"] == "corr-invalid-02"
        assert rt_client.get("/runtime/status").json()["completed_tasks"] == 0

        # 3. Valid authorized request flows through Gateway -> Phase 02 Compute Runtime
        valid = gw_client.post(
            "/api/v1/requests",
            headers={
                "Authorization": f"Bearer {analyst_token}",
                "X-Correlation-ID": "corr-valid-03",
            },
            json={
                "tenant_id": "acme-fin",
                "actor_id": "boundary-user",
                "category": "knowledge-query",
                "payload": {"question": "run runtime task"},
            },
        )
        assert valid.status_code == 202, valid.text
        v_body = valid.json()
        assert valid.headers["x-correlation-id"] == "corr-valid-03"
        assert v_body["correlation_id"] == "corr-valid-03"
        assert v_body["data"]["backend"] == "02-compute-runtime"
        assert v_body["data"]["task_status"] == "completed"
        assert rt_client.get("/runtime/status").json()["completed_tasks"] == 1

        # 4. When Phase 02 drains to 'stopped' (503), Phase 01 maps to controlled 503 + corr ID
        assert rt_client.post("/runtime/drain").status_code == 200
        drained_call = gw_client.post(
            "/api/v1/requests",
            headers={
                "Authorization": f"Bearer {analyst_token}",
                "X-Correlation-ID": "corr-drained-04",
            },
            json={
                "tenant_id": "acme-fin",
                "actor_id": "boundary-user",
                "category": "knowledge-query",
                "payload": {"question": "after drain"},
            },
        )
        assert drained_call.status_code == 503
        assert drained_call.headers["x-correlation-id"] == "corr-drained-04"
        assert drained_call.json()["correlation_id"] == "corr-drained-04"

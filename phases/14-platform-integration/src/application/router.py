"""FastAPI routes for Phase 14 Cross-Layer Platform Integration (Gate E)."""

from typing import Any

from fastapi import APIRouter, Request, Response

from application.models import (
    PlatformExecuteRequest,
    PlatformExecuteResponse,
    PlatformStatusResponse,
    TogglePlatformFaultRequest,
)


def build_platform_router() -> APIRouter:
    """Create FastAPI router exposing Gate E execution, status, and fault toggles."""
    router = APIRouter()

    @router.post(
        "/platform/execute",
        response_model=PlatformExecuteResponse,
        summary="Execute end-to-end Gate E flow across Phases 01-13",
        description=(
            "Runs a single correlated request through ingress auth (01), guardrails (10), "
            "workflow/runtime (03/02), state/msg/cache (04/05/06), RAG/inference/agent (07/08/09), "
            "egress redaction (10), telemetry/eval (11), DR snapshot (12), and FinOps (13)."
        ),
    )
    async def execute_platform(
        payload: PlatformExecuteRequest,
        request: Request,
        response: Response,
    ) -> PlatformExecuteResponse:
        res = request.app.state.container.runtime.execute(payload)
        response.headers["X-Correlation-Id"] = res.correlation_id
        return res

    @router.get(
        "/platform/status",
        response_model=PlatformStatusResponse,
        summary="Inspect unified platform readiness, DR, telemetry, and FinOps summary",
        description="Aggregates live operational state across all 13 mounted platform layers.",
    )
    async def platform_status(request: Request) -> PlatformStatusResponse:
        return request.app.state.container.runtime.status()

    @router.post(
        "/platform/faults/toggle",
        summary="Toggle faults across composed layers for Gate E integration testing",
        description=(
            "STATE-MUTATING FAULT INJECTION ENDPOINT: simulates or restores outages in phases "
            "08, 10, 11, 12, or 13 during Gate E testing."
        ),
    )
    async def toggle_fault(
        payload: TogglePlatformFaultRequest,
        request: Request,
    ) -> dict[str, Any]:
        return request.app.state.container.runtime.toggle_fault(
            target_phase=payload.target_phase,
            fault_active=payload.fault_active,
        )

    return router

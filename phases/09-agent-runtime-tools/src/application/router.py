"""FastAPI control plane with Swagger summaries & fault warnings for Phase 09 Agent Runtime."""

from config.settings import AgentRuntimeSettings
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from handlers.planner import DefaultSyntheticPlanner
from pydantic import BaseModel, ConfigDict

from application.agent_runtime import AgentRuntime, AgentRuntimeServiceError
from application.models import (
    AgentMetrics,
    AgentRunResponse,
    ApprovalDecisionRequest,
    ProbeStatus,
    StartAgentRunRequest,
    ToolInfo,
)
from application.tool_registry import ToolRegistry


class TogglePlannerRequest(BaseModel):
    """Simulate planner availability outage/restoration."""

    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {"available": True}})
    available: bool


class ResumeAgentRunRequest(BaseModel):
    """Resume an interrupted agent run with optional fault clearing."""

    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {"clear_faults": True}})
    clear_faults: bool = True


def create_agent_router(
    settings: AgentRuntimeSettings,
    registry: ToolRegistry,
    planner: DefaultSyntheticPlanner,
    runtime: AgentRuntime,
) -> APIRouter:
    """Build APIRouter for Phase 09 agent execution, tool inspection, approval, and probes."""
    router = APIRouter()

    @router.get("/", summary="Service metadata and Phase 09 endpoint directory")
    async def root() -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content={
                "service": settings.phase_name,
                "environment": settings.environment,
                "endpoints": {
                    "docs": "/docs",
                    "health": "/health",
                    "ready": "/ready",
                    "tools": "GET /tools",
                    "start_run": "POST /agent/runs",
                    "get_run": "GET /agent/runs/{run_id}",
                    "approve_run": "POST /agent/runs/{run_id}/approve",
                    "interrupt_run": "POST /agent/runs/{run_id}/interrupt",
                    "resume_run": "POST /agent/runs/{run_id}/resume",
                    "toggle_planner": "POST /planner/toggle",
                    "metrics": "GET /metrics",
                },
            },
        )

    @router.get("/health", response_model=ProbeStatus, summary="Liveness probe")
    def health() -> ProbeStatus:
        return ProbeStatus(service=settings.phase_name, status="ok", checks={"service": "ok"})

    @router.get(
        "/ready",
        response_model=ProbeStatus,
        summary="Readiness probe (503 when planner dependency unavailable)",
    )
    def ready() -> JSONResponse:
        ok = planner.is_available()
        payload = ProbeStatus(
            service=settings.phase_name,
            status="ready" if ok else "not_ready",
            checks={"planner": "ok" if ok else "unavailable"},
        )
        return JSONResponse(status_code=200 if ok else 503, content=payload.model_dump(mode="json"))

    @router.get("/tools", response_model=list[ToolInfo], summary="List synthetic tools & schemas")
    def list_tools() -> list[ToolInfo]:
        return registry.list_tools()

    @router.post(
        "/agent/runs",
        response_model=AgentRunResponse,
        summary="Start bounded iterative agent run with tool execution & approval pauses",
        description=(
            "Consequential actions (scale_service_replicas) pause in AWAITING_APPROVAL until "
            "POST /agent/runs/{run_id}/approve is called. Use simulate_tool_timeout or "
            "simulate_malformed_tool_output for failure testing."
        ),
    )
    def start_run(req: StartAgentRunRequest) -> JSONResponse:
        try:
            res = runtime.start_run(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except AgentRuntimeServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.get(
        "/agent/runs/{run_id}", response_model=AgentRunResponse, summary="Inspect agent run"
    )
    def get_run(run_id: str) -> JSONResponse:
        try:
            res = runtime.get_run(run_id)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except AgentRuntimeServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/agent/runs/{run_id}/approve",
        response_model=AgentRunResponse,
        summary="[State-Mutating] Approve or reject a paused high-risk tool action",
    )
    def approve_run(run_id: str, req: ApprovalDecisionRequest) -> JSONResponse:
        try:
            res = runtime.approve_run(run_id, req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except AgentRuntimeServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/agent/runs/{run_id}/interrupt",
        response_model=AgentRunResponse,
        summary="[Fault Injection] Interrupt an active or paused run cleanly",
    )
    def interrupt_run(run_id: str) -> JSONResponse:
        try:
            res = runtime.interrupt_run(run_id)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except AgentRuntimeServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/agent/runs/{run_id}/resume",
        response_model=AgentRunResponse,
        summary="Resume an interrupted agent run from saved checkpoint",
    )
    def resume_run(run_id: str, req: ResumeAgentRunRequest) -> JSONResponse:
        try:
            res = runtime.resume_run(run_id, clear_faults=req.clear_faults)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except AgentRuntimeServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/planner/toggle",
        summary="[Fault Injection] Toggle backing planner availability",
    )
    def toggle_planner(req: TogglePlannerRequest) -> JSONResponse:
        planner.set_available(req.available)
        return JSONResponse(status_code=200, content={"planner_available": req.available})

    @router.get("/metrics", response_model=AgentMetrics, summary="Read agent run & tool metrics")
    def metrics() -> AgentMetrics:
        snap = runtime.metrics_snapshot()
        return AgentMetrics(**snap)

    return router

"""FastAPI routes with Swagger summaries and state-mutation warnings for Phase 03."""

from config.settings import WorkflowSettings
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from handlers.orchestrator import OrchestratorError, WorkflowOrchestrator
from handlers.state_store import ExecutionStore
from handlers.task_handlers import TaskHandlerRegistry

from application.models import (
    ExecutionDetail,
    ExecutionSummary,
    OrchestratorMetrics,
    ProbeStatus,
    ResumeExecutionRequest,
    StartExecutionRequest,
)


def create_workflow_router(
    settings: WorkflowSettings,
    store: ExecutionStore,
    handlers: TaskHandlerRegistry,
    orchestrator: WorkflowOrchestrator,
) -> APIRouter:
    """Build APIRouter for Phase 03 orchestration and probe endpoints."""
    router = APIRouter()

    @router.get("/", summary="Service overview and safe endpoint directory")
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
                    "start_execution": "POST /executions",
                    "list_executions": "GET /executions",
                    "get_execution": "GET /executions/{execution_id}",
                    "resume_execution": "POST /executions/{execution_id}/resume",
                    "interrupt_execution": "POST /executions/{execution_id}/interrupt",
                    "cancel_execution": "POST /executions/{execution_id}/cancel",
                    "metrics": "GET /metrics",
                },
            },
        )

    @router.get("/health", response_model=ProbeStatus, summary="Liveness probe")
    def health() -> ProbeStatus:
        return ProbeStatus(
            service=settings.phase_name,
            status="ok",
            checks={"orchestrator": "ok"},
        )

    @router.get(
        "/ready",
        response_model=ProbeStatus,
        summary="Readiness probe (503 when checkpoint store or task processors unavailable)",
    )
    def ready() -> JSONResponse:
        store_ok = store.is_available()
        proc_ok = handlers.is_processor_ready()
        all_ok = store_ok and proc_ok
        payload = ProbeStatus(
            service=settings.phase_name,
            status="ready" if all_ok else "not_ready",
            checks={
                "state_store": "ok" if store_ok else "unavailable",
                "task_processor": "ok" if proc_ok else "unavailable",
            },
        )
        return JSONResponse(
            status_code=200 if all_ok else 503,
            content=payload.model_dump(mode="json"),
        )

    @router.post(
        "/executions",
        response_model=ExecutionDetail,
        summary="Start 5-step workflow execution (supports idempotency, pause, and fault tests)",
        description=(
            "Runs receive -> validate -> process -> verify -> complete. "
            "Use default Swagger values for a clean SUCCEEDED run; set pause_after_step "
            "before testing POST /executions/{id}/resume."
        ),
    )
    def start_execution(req: StartExecutionRequest) -> JSONResponse:
        try:
            detail = orchestrator.start_execution(req)
            code = 200 if detail.status in {"SUCCEEDED", "PAUSED"} else 422
            if detail.status == "TIMED_OUT":
                code = 504
            elif detail.status == "FAILED":
                code = 422 if detail.error_code == "PERMANENT_TASK_ERROR" else 502
            return JSONResponse(status_code=code, content=detail.model_dump(mode="json"))
        except OrchestratorError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.get(
        "/executions",
        response_model=list[ExecutionSummary],
        summary="List tracked workflow executions and checkpoint indices",
    )
    def list_executions() -> list[ExecutionSummary]:
        return store.list_summaries()

    @router.get(
        "/executions/{execution_id}",
        response_model=ExecutionDetail,
        summary="Inspect execution status, checkpointed steps, and transition history",
    )
    def get_execution(execution_id: str) -> JSONResponse:
        try:
            detail = orchestrator.get_execution(execution_id)
            return JSONResponse(status_code=200, content=detail.model_dump(mode="json"))
        except OrchestratorError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/executions/{execution_id}/resume",
        response_model=ExecutionDetail,
        summary="Resume a PAUSED or INTERRUPTED workflow from its saved checkpoint",
        description=(
            "Mutates state from PAUSED or INTERRUPTED to RUNNING and finishes remaining steps. "
            "Returns 409 INVALID_TRANSITION if called on an already SUCCEEDED workflow."
        ),
    )
    def resume_execution(
        execution_id: str,
        body: ResumeExecutionRequest | None = None,
    ) -> JSONResponse:
        try:
            detail = orchestrator.resume_execution(execution_id, body)
            code = 200 if detail.status in {"SUCCEEDED", "PAUSED"} else 502
            if detail.status == "TIMED_OUT":
                code = 504
            return JSONResponse(status_code=code, content=detail.model_dump(mode="json"))
        except OrchestratorError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/executions/{execution_id}/interrupt",
        response_model=ExecutionDetail,
        summary="[Fault Injection] Interrupt a non-terminal workflow preserving checkpoint",
        description=(
            "State-mutating fault simulation: transitions PAUSED/RUNNING workflow to "
            "INTERRUPTED so recovery via /resume can be verified."
        ),
    )
    def interrupt_execution(execution_id: str) -> JSONResponse:
        try:
            detail = orchestrator.interrupt_execution(execution_id)
            return JSONResponse(status_code=200, content=detail.model_dump(mode="json"))
        except OrchestratorError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/executions/{execution_id}/cancel",
        response_model=ExecutionDetail,
        summary="[State-Mutating] Cancel a non-terminal workflow (moves to terminal CANCELLED)",
        description=(
            "Terminal action: cancels a PAUSED or INTERRUPTED execution so it can no longer "
            "be resumed."
        ),
    )
    def cancel_execution(execution_id: str) -> JSONResponse:
        try:
            detail = orchestrator.cancel_execution(execution_id)
            return JSONResponse(status_code=200, content=detail.model_dump(mode="json"))
        except OrchestratorError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.get("/metrics", response_model=OrchestratorMetrics, summary="Read orchestrator metrics")
    def metrics() -> OrchestratorMetrics:
        return store.metrics_snapshot()

    return router

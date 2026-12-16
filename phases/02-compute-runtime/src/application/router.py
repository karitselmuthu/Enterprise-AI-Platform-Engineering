"""HTTP routes for Phase 02 Compute & Runtime probes, tasks, and diagnostics."""

import os

from config.settings import RuntimeSettings
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from handlers.shutdown import ShutdownController
from handlers.task_runner import RuntimeErrorStatus, TaskRunner
from handlers.telemetry import get_rss_memory_mb

from application.lifecycle import RuntimeLifecycle
from application.models import RuntimeStatus, TaskRequest


def create_runtime_router(
    settings: RuntimeSettings,
    lifecycle: RuntimeLifecycle,
    task_runner: TaskRunner,
    shutdown_controller: ShutdownController,
) -> APIRouter:
    """Build APIRouter for runtime lifecycle probes and bounded task execution."""
    router = APIRouter()

    @router.get("/")
    async def root() -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content={
                "service": settings.phase_name,
                "instance_id": lifecycle.instance_id,
                "state": lifecycle.state,
                "endpoints": {
                    "docs": "/docs",
                    "health": "/health",
                    "ready": "/ready",
                    "status": "/runtime/status",
                    "execute": "POST /tasks/execute",
                },
            },
        )

    @router.get("/health")
    def health() -> JSONResponse:
        probe = lifecycle.liveness()
        code = 200 if probe.healthy else 503
        return JSONResponse(status_code=code, content=probe.model_dump(mode="json"))

    @router.get("/ready")
    def ready() -> JSONResponse:
        probe = lifecycle.readiness()
        code = 200 if probe.ready else 503
        return JSONResponse(status_code=code, content=probe.model_dump(mode="json"))

    @router.get("/runtime/status", response_model=RuntimeStatus)
    def runtime_status() -> RuntimeStatus:
        in_flight, completed, rejected, failed = lifecycle.counts()
        return RuntimeStatus(
            service=settings.phase_name,
            instance_id=lifecycle.instance_id,
            pid=os.getpid(),
            state=lifecycle.state,
            uptime_seconds=lifecycle.uptime_seconds,
            in_flight_tasks=in_flight,
            completed_tasks=completed,
            rejected_tasks=rejected,
            failed_tasks=failed,
            max_concurrent_tasks=settings.max_concurrent_tasks,
            rss_memory_mb=get_rss_memory_mb(),
            memory_limit_mb=settings.memory_limit_mb,
            graceful_shutdown_completed=lifecycle.graceful_shutdown_completed,
        )

    @router.post("/tasks/execute")
    def execute_task(task: TaskRequest) -> JSONResponse:
        try:
            result = task_runner.execute(task)
            return JSONResponse(status_code=200, content=result.model_dump(mode="json"))
        except RuntimeErrorStatus as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error_code": exc.error_code,
                    "message": exc.message,
                    "instance_id": lifecycle.instance_id,
                },
            )

    @router.post(
        "/runtime/drain",
        summary="Trigger graceful drain (switches /ready to 503 and stops task admission)",
    )
    def trigger_drain() -> JSONResponse:
        drained = shutdown_controller.initiate_shutdown(reason="HTTP_DRAIN")
        return JSONResponse(
            status_code=200,
            content={"state": lifecycle.state, "graceful_drain": drained},
        )

    return router

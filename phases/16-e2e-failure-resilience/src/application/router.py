"""FastAPI routes for Phase 16 End-to-End Failure & Resilience Validation."""

from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from handlers.aws_adapters import DynamoDbUnavailableError

from application.ai_cascade import AiCascadeRunner
from application.contracts import (
    AiCascadeRequest,
    AiCascadeResult,
    ExecutionRecord,
    FaultScenarioSpec,
    FaultToggleRequest,
    ResilienceExecuteRequest,
    ResumeExecutionRequest,
)
from application.scenarios import (
    FAILURE_SCENARIOS,
    FaultInjectionDisabledError,
    ensure_fault_allowed,
)
from application.workflow_engine import (
    ExecutionNotFoundError,
    IdempotencyConflictError,
    NonRecoverableStateError,
)


def build_resilience_router() -> APIRouter:
    """Create the Phase 16 API Gateway ingress router."""
    router = APIRouter(prefix="/resilience", tags=["phase-16-resilience"])

    @router.get(
        "/scenarios",
        response_model=list[FaultScenarioSpec],
        summary="List controlled failure scenarios (read-only)",
        description=(
            "Returns the six documented Phase 16 fault scenarios, triggers, expected states, "
            "recovery behaviors, and collected evidence fields."
        ),
    )
    async def list_scenarios() -> list[FaultScenarioSpec]:
        return list(FAILURE_SCENARIOS.values())

    @router.post(
        "/execute",
        response_model=ExecutionRecord,
        summary="Execute end-to-end resilience workflow (idempotent, side-effecting)",
        description=(
            "Receives a Phase 15 candidate request via API Gateway ingress, validates caller role "
            "and DynamoDB idempotency lock, orchestrates Step Functions Retry/Catch execution, "
            "persists immutable S3 artifact, and records CloudWatch Logs. Non-'none' "
            "fault_scenario values require ALLOW_FAULT_INJECTION=true in non-production configs."
        ),
    )
    async def execute_workflow(
        body: ResilienceExecuteRequest, request: Request, response: Response
    ) -> ExecutionRecord:
        container = request.app.state.container
        try:
            record = container.engine.execute(body)
        except FaultInjectionDisabledError as exc:
            raise HTTPException(
                status_code=403,
                detail={"error_code": "FAULT_INJECTION_DISABLED", "message": str(exc)},
            ) from exc
        except IdempotencyConflictError as exc:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "IDEMPOTENCY_CONFLICT", "message": str(exc)},
            ) from exc
        except DynamoDbUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "DYNAMODB_UNAVAILABLE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-ID"] = record.correlation_id
        return record

    @router.get(
        "/executions/{execution_id}",
        response_model=ExecutionRecord,
        summary="Inspect execution state and evidence (read-only)",
        description="Fetches DynamoDB execution state, attempt history, checkpoint, and S3 URI.",
    )
    async def get_execution(execution_id: str, request: Request) -> ExecutionRecord:
        container = request.app.state.container
        try:
            return container.engine.get_execution(execution_id)
        except ExecutionNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail={"error_code": "EXECUTION_NOT_FOUND", "message": str(exc)},
            ) from exc
        except DynamoDbUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "DYNAMODB_UNAVAILABLE", "message": str(exc)},
            ) from exc

    @router.post(
        "/executions/{execution_id}/resume",
        response_model=ExecutionRecord,
        summary="Resume interrupted or failed execution from checkpoint (STATE-MUTATING)",
        description=(
            "STATE-MUTATING: Resumes an INTERRUPTED or ARTIFACT_STORAGE_FAILURE execution from its "
            "persisted DynamoDB checkpoint without repeating completed task side effects."
        ),
    )
    async def resume_execution(
        execution_id: str, body: ResumeExecutionRequest, request: Request
    ) -> ExecutionRecord:
        container = request.app.state.container
        try:
            return container.engine.resume(execution_id, body)
        except ExecutionNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail={"error_code": "EXECUTION_NOT_FOUND", "message": str(exc)},
            ) from exc
        except NonRecoverableStateError as exc:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "NON_RECOVERABLE_STATE", "message": str(exc)},
            ) from exc

    @router.post(
        "/faults/toggle",
        summary="Toggle test-only dependency faults (STATE-MUTATING, TEST CONFIG ONLY)",
        description=(
            "STATE-MUTATING FAULT INJECTION: Enables or clears simulated S3, DynamoDB, "
            "transient task, or IAM denial faults. Requires ALLOW_FAULT_INJECTION=true and "
            "never allowed when PLATFORM_ENV=prod."
        ),
    )
    async def toggle_fault(body: FaultToggleRequest, request: Request) -> dict[str, Any]:
        container = request.app.state.container
        try:
            if body.fault_active:
                ensure_fault_allowed(
                    settings=container.settings,
                    fault_scenario="transient_task_error",
                    fault_source=body.source,
                )
        except FaultInjectionDisabledError as exc:
            raise HTTPException(
                status_code=403,
                detail={"error_code": "FAULT_INJECTION_DISABLED", "message": str(exc)},
            ) from exc
        adapter = container.adapter
        if body.target == "s3":
            adapter.fault_s3_down = body.fault_active
        elif body.target == "dynamodb":
            adapter.fault_dynamodb_down = body.fault_active
        elif body.target == "task_transient":
            adapter.fault_task_transient = body.fault_active
        elif body.target == "access_denied":
            adapter.fault_access_denied = body.fault_active
        return {"target": body.target, "fault_active": body.fault_active}

    @router.get(
        "/status",
        summary="Inspect resilience service status & CloudWatch log buffer (read-only)",
        description="Returns active test-fault flags, total executions, and recent redacted logs.",
    )
    async def resilience_status(request: Request) -> dict[str, Any]:
        container = request.app.state.container
        adapter = container.adapter
        return {
            "phase": container.settings.phase_name,
            "environment": container.settings.environment,
            "allow_fault_injection": container.settings.allow_fault_injection,
            "total_executions": len(adapter.records_by_id),
            "total_artifacts": len(adapter.s3_objects),
            "active_faults": {
                "s3": adapter.fault_s3_down,
                "dynamodb": adapter.fault_dynamodb_down,
                "task_transient": adapter.fault_task_transient,
                "access_denied": adapter.fault_access_denied,
            },
            "recent_logs": adapter.log_events[-20:],
        }

    @router.post(
        "/ai-cascade",
        response_model=AiCascadeResult,
        summary="Run synthetic SDLC triage cascade (Claude / Ollama -> Step Functions)",
        description=(
            "Evaluates triage invariants across Claude or Ollama (mock or live) and forwards "
            "valid orders into Phase 16 Step Functions execution."
        ),
    )
    async def run_ai_cascade(body: AiCascadeRequest, request: Request) -> AiCascadeResult:
        container = request.app.state.container
        runner = AiCascadeRunner(settings=container.settings, engine=container.engine)
        try:
            return runner.run(body)
        except FaultInjectionDisabledError as exc:
            raise HTTPException(
                status_code=403,
                detail={"error_code": "FAULT_INJECTION_DISABLED", "message": str(exc)},
            ) from exc

    return router

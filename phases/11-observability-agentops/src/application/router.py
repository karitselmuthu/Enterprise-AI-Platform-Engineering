"""FastAPI routes for Phase 11 Observability, Evaluation & LLMOps."""

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, Response

from application.evaluator import UnknownPromptVersionError
from application.models import (
    EvaluationRequest,
    EvaluationResult,
    ExporterToggleRequest,
    PromptVersionRequest,
    ReviewCase,
    TraceBatchRequest,
    TraceEventRequest,
    TraceRecord,
)


def build_observability_router() -> APIRouter:
    """Create FastAPI router exposing traces, evaluations, prompts, metrics, and outage toggles."""
    router = APIRouter()

    @router.post(
        "/telemetry/traces",
        response_model=TraceRecord,
        summary="Ingest correlated trace span with automatic redaction",
        description=(
            "Records correlated execution telemetry across layers. Scrubs credentials/PII before "
            "persistence and buffers spans cleanly during simulated exporter outages."
        ),
    )
    async def ingest_trace(
        payload: TraceEventRequest,
        request: Request,
        response: Response,
    ) -> TraceRecord:
        container = request.app.state.container
        record = container.telemetry_service.record_trace(payload)
        response.headers["X-Correlation-Id"] = record.correlation_id
        return record

    @router.post(
        "/telemetry/traces/batch",
        summary="Ingest all trace spans of a request in one call",
        description="Applies the same redaction and outage buffering as single-span ingestion.",
    )
    async def ingest_trace_batch(payload: TraceBatchRequest, request: Request) -> dict[str, int]:
        service = request.app.state.container.telemetry_service
        service.record_request(payload.events)
        return {"accepted": len(payload.events)}

    @router.get(
        "/telemetry/traces",
        summary="Query exported telemetry spans",
        description="Retrieves exported trace records, optionally filtered by correlation_id.",
    )
    async def list_traces(
        request: Request,
        correlation_id: str | None = Query(default=None),
    ) -> dict[str, Any]:
        traces = request.app.state.container.telemetry_service.query_traces(
            correlation_id=correlation_id
        )
        return {"count": len(traces), "traces": traces}

    @router.post(
        "/telemetry/exporter/toggle",
        summary="Simulate telemetry exporter outage and recovery flush",
        description=(
            "STATE-MUTATING FAULT INJECTION ENDPOINT: toggles exporter_outage. When restored to "
            "false, automatically flushes buffered spans to exported trace storage."
        ),
    )
    async def toggle_exporter(
        payload: ExporterToggleRequest,
        request: Request,
    ) -> dict[str, Any]:
        ts = request.app.state.container.telemetry_service
        ts.exporter_outage = payload.exporter_outage
        flushed = 0 if payload.exporter_outage else ts.flush_buffer()
        return {"exporter_outage": ts.exporter_outage, "flushed_count": flushed}

    @router.post(
        "/prompts/register",
        summary="Register an approved prompt version",
        description="Adds a prompt version tag to the active LLMOps registry.",
    )
    async def register_prompt(
        payload: PromptVersionRequest,
        request: Request,
    ) -> dict[str, list[str]]:
        try:
            versions = request.app.state.container.evaluation_service.register_prompt_version(
                payload.version
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail={"error_code": "INVALID_PROMPT_VERSION", "message": str(exc)},
            ) from exc
        return {"active_prompt_versions": versions}

    @router.post(
        "/evaluations/run",
        response_model=EvaluationResult,
        summary="Evaluate AI response quality and detect regressions",
        description=(
            "Evaluates groundedness, output completeness, latency, and prompt version lineage "
            "against min_eval_score. Rejects unregistered prompt versions with HTTP 400."
        ),
    )
    async def run_evaluation(
        payload: EvaluationRequest,
        request: Request,
        response: Response,
    ) -> EvaluationResult:
        container = request.app.state.container
        ev = container.evaluation_service
        try:
            result = ev.evaluate(payload)
        except UnknownPromptVersionError as exc:
            raise HTTPException(
                status_code=400,
                detail={"error_code": "UNKNOWN_PROMPT_VERSION", "message": str(exc)},
            ) from exc
        if container.telemetry_service.exporter is not None:
            container.telemetry_service.exporter.export_evaluation(result)
        response.headers["X-Correlation-Id"] = result.correlation_id
        return result

    @router.get(
        "/evaluations/review-queue",
        response_model=list[ReviewCase],
        summary="List failed evaluations waiting for human review",
        description=(
            "Returns the most recent failed evaluations with personal data masked. Add the useful "
            "ones, with the correct expected answer, to the Phase 15 golden set."
        ),
    )
    async def review_queue(request: Request) -> list[ReviewCase]:
        return list(request.app.state.container.evaluation_service.review_queue)

    @router.get(
        "/metrics",
        summary="Inspect telemetry metrics and regression counters",
        description="Returns span counts, P95 latency, buffer depth, and evaluation totals.",
    )
    async def get_metrics(request: Request) -> dict[str, Any]:
        c = request.app.state.container
        return c.telemetry_service.summary_metrics(
            eval_count=len(c.evaluation_service.results),
            regression_count=c.evaluation_service.regression_count,
        )

    return router

"""FastAPI routes with Swagger summaries and fault warnings for Phase 08 Inference."""

from config.settings import InferenceSettings
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from providers.mock_provider import MockModelProvider

from application.inference_service import InferenceService, InferenceServiceError
from application.models import (
    InferenceRequest,
    InferenceResponse,
    InferenceServiceMetrics,
    ModelCatalogEntry,
    ProbeStatus,
    ToggleProviderRequest,
)


def create_inference_router(
    settings: InferenceSettings,
    provider: MockModelProvider,
    inference_service: InferenceService,
) -> APIRouter:
    """Build APIRouter for inference completion, model catalog, fault toggles, and probes."""
    router = APIRouter()

    @router.get("/", summary="Service metadata and Phase 08 endpoint directory")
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
                    "models": "GET /models",
                    "complete": "POST /inference/complete",
                    "toggle_provider": "POST /providers/toggle",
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
        summary="Readiness probe (503 when all model tiers unavailable)",
    )
    def ready() -> JSONResponse:
        avail = sum(1 for item in inference_service.list_catalog() if item.available)
        ready_ok = avail > 0
        payload = ProbeStatus(
            service=settings.phase_name,
            status="ready" if ready_ok else "not_ready",
            checks={"available_models": str(avail)},
        )
        return JSONResponse(
            status_code=200 if ready_ok else 503,
            content=payload.model_dump(mode="json"),
        )

    @router.get(
        "/models",
        response_model=list[ModelCatalogEntry],
        summary="List configured model tiers, versions, pricing, and live availability",
    )
    def list_models() -> list[ModelCatalogEntry]:
        return inference_service.list_catalog()

    @router.post(
        "/inference/complete",
        response_model=InferenceResponse,
        summary="Route prompt to appropriate model tier with fallback and token/cost accounting",
        description=(
            "Routes by task_class unless preferred_model is specified. Automatically falls back to "
            "approved tiers on 429/502/503/504 when allow_fallback=true. Returns abstained=true "
            "if rag_answered=false."
        ),
    )
    def complete(req: InferenceRequest) -> JSONResponse:
        try:
            res = inference_service.complete(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except InferenceServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/providers/toggle",
        summary="[Fault Injection] Inject or clear provider failure modes per model tier",
        description=(
            "Sets fault_mode ('ok', 'unavailable', 'throttled', 'timeout', 'malformed') for a "
            "model_id to verify fallback chains and recovery. Reset to 'ok' after testing."
        ),
    )
    def toggle_provider(req: ToggleProviderRequest) -> JSONResponse:
        provider.set_fault_mode(req.model_id, req.fault_mode)
        return JSONResponse(
            status_code=200,
            content={"model_id": req.model_id, "fault_mode": req.fault_mode},
        )

    @router.get(
        "/metrics",
        response_model=InferenceServiceMetrics,
        summary="Read token consumption, fallback counts, and USD spend metrics",
    )
    def metrics() -> InferenceServiceMetrics:
        snap = inference_service.metrics_snapshot()
        return InferenceServiceMetrics(
            available_models=int(snap["available_models"]),
            total_requests=int(snap["total_requests"]),
            fallback_count=int(snap["fallback_count"]),
            abstention_count=int(snap["abstention_count"]),
            failed_requests=int(snap["failed_requests"]),
            total_tokens_consumed=int(snap["total_tokens_consumed"]),
            total_cost_usd=float(snap["total_cost_usd"]),
        )

    return router

"""FastAPI control plane with Swagger summaries for Phase 06 Caching & Performance."""

from config.settings import CacheSettings
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from application.cache_service import CacheService, CacheServiceError
from application.models import (
    CacheMetrics,
    InvalidateCacheRequest,
    InvalidateResponse,
    OriginUpdateRequest,
    OriginUpdateResponse,
    ProbeStatus,
    ReadWorkloadRequest,
    ReadWorkloadResponse,
    ToggleCacheRequest,
)


def create_cache_router(settings: CacheSettings, cache_service: CacheService) -> APIRouter:
    """Build APIRouter for workload reads, origin updates, invalidation, and metrics."""
    router = APIRouter()

    @router.get("/", summary="Service metadata and Phase 06 endpoint directory")
    async def root() -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content={
                "service": settings.phase_name,
                "backend": settings.backend,
                "endpoints": {
                    "docs": "/docs",
                    "health": "/health",
                    "ready": "/ready",
                    "read_workload": "POST /workload/read",
                    "update_origin": "PUT /workload/origin",
                    "invalidate_cache": "POST /cache/invalidate",
                    "toggle_cache": "POST /cache/toggle",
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
        summary="Readiness probe (reports ready when fail-open or cache active)",
    )
    def ready() -> JSONResponse:
        cache_ok = cache_service.is_available()
        ready_ok = cache_ok or settings.fail_open_on_cache_error
        payload = ProbeStatus(
            service=settings.phase_name,
            status="ready" if ready_ok else "not_ready",
            checks={"cache": "ok" if cache_ok else "degraded_fail_open"},
        )
        return JSONResponse(
            status_code=200 if ready_ok else 503,
            content=payload.model_dump(mode="json"),
        )

    @router.post(
        "/workload/read",
        response_model=ReadWorkloadResponse,
        summary="Execute read via Cache-Aside (set use_cache=false to measure uncached baseline)",
        description=(
            "First read misses and calls origin (~15ms). Repeated reads within TTL hit cache "
            "(<1ms). Set use_cache=false for baseline timing."
        ),
    )
    def read_workload(req: ReadWorkloadRequest) -> JSONResponse:
        try:
            res = cache_service.read(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except CacheServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.put(
        "/workload/origin",
        response_model=OriginUpdateResponse,
        summary="Update origin data and invalidate cache automatically",
        description=(
            "Increments origin_version and invalidates the matching cache entry unless "
            "skip_invalidation=true (for stale-read failure tests)."
        ),
    )
    def update_origin(req: OriginUpdateRequest) -> OriginUpdateResponse:
        return cache_service.update_origin(req)

    @router.post(
        "/cache/invalidate",
        response_model=InvalidateResponse,
        summary="[State-Mutating] Invalidate one cache key or all keys for a tenant",
    )
    def invalidate_cache(req: InvalidateCacheRequest) -> JSONResponse:
        try:
            res = cache_service.invalidate(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except CacheServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/cache/toggle",
        summary="[Fault Injection] Simulate cache outage (available=false) or recovery",
        description=(
            "Switches cache availability cleanly for fail-open fallback tests. "
            "Leave available=true for normal cached speedup."
        ),
    )
    def toggle_cache(req: ToggleCacheRequest) -> JSONResponse:
        cache_service.set_available(req.available)
        return JSONResponse(status_code=200, content={"cache_available": req.available})

    @router.get(
        "/metrics",
        response_model=CacheMetrics,
        summary="Read cache hit rate & latency stats",
    )
    def metrics() -> CacheMetrics:
        return cache_service.metrics()

    return router

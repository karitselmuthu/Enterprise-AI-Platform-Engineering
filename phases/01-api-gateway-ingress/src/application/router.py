"""HTTP routes implementing Phase 01 API Gateway ingress endpoints."""

import time
from typing import Annotated

from config.settings import GatewaySettings
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from handlers.authentication import JWTAuthenticator
from handlers.authorization import Authorizer
from handlers.error_handler import BackendUnavailableError, GatewayError
from handlers.rate_limiter import InMemoryRateLimiter
from handlers.response_handler import build_success_response
from handlers.validation import RequestValidator
from middleware.correlation import get_correlation_id
from middleware.logging import GatewayLogger
from middleware.metrics import MetricsRegistry

from application.mock_backend import BackendRouter
from application.models import GatewayRequest, HealthStatus

_bearer_scheme = HTTPBearer(auto_error=False)
_BearerCreds = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)]
_REQUEST_BODY_OPENAPI = {
    "required": True,
    "content": {
        "application/json": {
            "schema": GatewayRequest.model_json_schema(),
            "example": {
                "tenant_id": "acme-fin",
                "actor_id": "analyst-01",
                "category": "knowledge-query",
                "payload": {"question": "What is the gateway SLA?"},
            },
        }
    },
}


def create_router(
    settings: GatewaySettings,
    authenticator: JWTAuthenticator,
    authorizer: Authorizer,
    rate_limiter: InMemoryRateLimiter,
    validator: RequestValidator,
    backend_router: BackendRouter,
    logger: GatewayLogger,
    metrics: MetricsRegistry,
) -> APIRouter:
    """Create APIRouter wired with the Phase 01 ingress policy pipeline."""
    router = APIRouter()

    @router.get("/")
    async def root(request: Request) -> JSONResponse:
        corr_id = getattr(request.state, "correlation_id", get_correlation_id())
        return JSONResponse(
            status_code=200,
            content={
                "service": settings.phase_name,
                "status": "running",
                "correlation_id": corr_id,
                "endpoints": {
                    "docs": "/docs",
                    "health": "/health",
                    "ready": "/ready",
                    "validate": "POST /api/v1/requests/validate",
                    "requests": "POST /api/v1/requests",
                    "metrics": "GET /metrics (requires metrics:read or admin)",
                },
            },
            headers={"X-Correlation-ID": corr_id},
        )

    @router.get("/health", response_model=HealthStatus, summary="Liveness probe")
    async def health(request: Request) -> JSONResponse:
        corr_id = getattr(request.state, "correlation_id", get_correlation_id())
        payload = HealthStatus(
            service=settings.phase_name,
            status="ok",
            correlation_id=corr_id,
            checks={"gateway": "ok"},
        )
        metrics.record("GET /health", 200, 0.1)
        return JSONResponse(
            status_code=200,
            content=payload.model_dump(mode="json"),
            headers={"X-Correlation-ID": corr_id},
        )

    @router.get(
        "/ready",
        response_model=HealthStatus,
        summary="Readiness probe (checks auth provider & backend availability)",
    )
    async def ready(request: Request) -> JSONResponse:
        corr_id = getattr(request.state, "correlation_id", get_correlation_id())
        backend_ok = backend_router.is_ready()
        auth_ok = authenticator.provider_available
        all_ok = backend_ok and auth_ok
        if not all_ok:
            raise BackendUnavailableError("Gateway readiness check failed")
        payload = HealthStatus(
            service=settings.phase_name,
            status="ready",
            correlation_id=corr_id,
            checks={"auth": "ok", "backend": "ok"},
        )
        metrics.record("GET /ready", 200, 0.1)
        return JSONResponse(
            status_code=200,
            content=payload.model_dump(mode="json"),
            headers={"X-Correlation-ID": corr_id},
        )

    @router.post(
        "/api/v1/requests/validate",
        summary="Dry-run request validation (requires Bearer JWT; does not dispatch backend)",
        openapi_extra={"requestBody": _REQUEST_BODY_OPENAPI},
    )
    async def validate_request(
        request: Request,
        _credentials: _BearerCreds = None,
    ) -> JSONResponse:
        return await _handle_ingress(
            request, route_key="POST /api/v1/requests/validate", dispatch=False
        )

    @router.post(
        "/api/v1/requests",
        summary="Validate, rate-limit, and dispatch request to backend (requires Bearer JWT)",
        openapi_extra={"requestBody": _REQUEST_BODY_OPENAPI},
    )
    async def submit_request(
        request: Request,
        _credentials: _BearerCreds = None,
    ) -> JSONResponse:
        return await _handle_ingress(request, route_key="POST /api/v1/requests", dispatch=True)

    @router.get(
        "/metrics",
        summary="Read gateway metrics (requires Bearer JWT with admin role or metrics:read scope)",
    )
    async def get_metrics(
        request: Request,
        _credentials: _BearerCreds = None,
    ) -> JSONResponse:
        start = time.perf_counter()
        corr_id = getattr(request.state, "correlation_id", get_correlation_id())
        try:
            auth_ctx = authenticator.authenticate(request.headers.get("authorization"))
            authorizer.authorize_route("GET /metrics", auth_ctx)
        except GatewayError as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            metrics.record("GET /metrics", exc.status_code, elapsed_ms, exc.error_code)
            logger.emit(
                "WARNING",
                "metrics_access_denied",
                route="GET /metrics",
                error_code=exc.error_code,
            )
            raise

        snapshot = metrics.snapshot()
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        metrics.record("GET /metrics", 200, elapsed_ms)
        return JSONResponse(
            status_code=200,
            content=snapshot.model_dump(mode="json"),
            headers={"X-Correlation-ID": corr_id},
        )

    async def _handle_ingress(request: Request, route_key: str, dispatch: bool) -> JSONResponse:
        start = time.perf_counter()
        corr_id = getattr(request.state, "correlation_id", get_correlation_id())
        req_id = corr_id
        try:
            auth_ctx = authenticator.authenticate(request.headers.get("authorization"))
            authorizer.authorize_route(route_key, auth_ctx)
            rate_limiter.enforce(f"{auth_ctx.tenant_id}:{auth_ctx.subject}")
            raw_body = await request.body()
            validated = validator.validate(
                content_type=request.headers.get("content-type"),
                content_length=request.headers.get("content-length"),
                raw_body=raw_body,
            )
            req_id = validated.request_id
            request.state.request_id = req_id
            authorizer.authorize_request(validated.category, validated.tenant_id, auth_ctx)

            if not dispatch:
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                metrics.record(route_key, 200, elapsed_ms)
                logger.emit(
                    "INFO",
                    "request_validated",
                    route=route_key,
                    request_id=req_id,
                    tenant_id=validated.tenant_id,
                    category=validated.category,
                    latency_ms=round(elapsed_ms, 3),
                )
                return build_success_response(
                    request_id=req_id,
                    correlation_id=corr_id,
                    status="validated",
                    data={"valid": True, "category": validated.category},
                    http_status=200,
                )

            backend_result = backend_router.dispatch(
                validated, timeout_seconds=settings.backend_timeout_seconds
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            metrics.record(route_key, 202, elapsed_ms)
            logger.emit(
                "INFO",
                "request_dispatched",
                route=route_key,
                request_id=req_id,
                tenant_id=validated.tenant_id,
                category=validated.category,
                backend=backend_result.get("backend"),
                failover_used=backend_result.get("failover_used", False),
                latency_ms=round(elapsed_ms, 3),
            )
            return build_success_response(
                request_id=req_id,
                correlation_id=corr_id,
                status="accepted",
                data=backend_result,
                http_status=202,
            )
        except GatewayError as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            metrics.record(route_key, exc.status_code, elapsed_ms, exc.error_code)
            logger.emit(
                "WARNING",
                "request_rejected",
                route=route_key,
                request_id=req_id,
                status_code=exc.status_code,
                error_code=exc.error_code,
                latency_ms=round(elapsed_ms, 3),
            )
            raise

    return router

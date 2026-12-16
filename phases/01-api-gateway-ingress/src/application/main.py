"""FastAPI application initialization for Phase 01 API Gateway."""

from dataclasses import dataclass

from config.settings import GatewaySettings, load_settings
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from handlers.authentication import JWTAuthenticator
from handlers.authorization import Authorizer
from handlers.error_handler import GatewayError, error_to_http_response
from handlers.rate_limiter import InMemoryRateLimiter
from handlers.validation import RequestValidator
from middleware.correlation import CorrelationMiddleware, get_correlation_id
from middleware.logging import GatewayLogger
from middleware.metrics import MetricsRegistry

from application.mock_backend import BackendRouter, MockBackend
from application.router import create_router


@dataclass
class GatewayContainer:
    """Holds live Phase 01 gateway components for runtime and test inspection."""

    settings: GatewaySettings
    authenticator: JWTAuthenticator
    authorizer: Authorizer
    rate_limiter: InMemoryRateLimiter
    validator: RequestValidator
    primary_backend: MockBackend
    alternate_backend: MockBackend
    backend_router: BackendRouter
    logger: GatewayLogger
    metrics: MetricsRegistry


def create_app(
    settings: GatewaySettings | None = None,
    primary_backend: MockBackend | None = None,
    alternate_backend: MockBackend | None = None,
    logger: GatewayLogger | None = None,
    rate_limiter: InMemoryRateLimiter | None = None,
) -> FastAPI:
    """Build and wire the Phase 01 FastAPI gateway application."""
    cfg = settings or load_settings()
    primary = primary_backend or MockBackend(name="primary-backend", available=True)
    alternate = alternate_backend or MockBackend(name="alternate-backend", available=False)
    backend_router = BackendRouter(
        primary=primary,
        alternate=alternate,
        failover_enabled=cfg.failover_enabled,
    )
    authenticator = JWTAuthenticator(cfg)
    authorizer = Authorizer(cfg)
    limiter = rate_limiter or InMemoryRateLimiter(
        requests_per_window=cfg.rate_limit_requests,
        window_seconds=cfg.rate_limit_window_seconds,
        enabled=cfg.rate_limit_enabled,
    )
    validator = RequestValidator(cfg)
    gw_logger = logger or GatewayLogger(
        level=cfg.log_level,
        redact_keys=cfg.redact_keys,
        fail_open=cfg.fail_open_on_logging_error,
    )
    metrics = MetricsRegistry()

    app = FastAPI(
        title="Enterprise AI Platform — Phase 01 API Gateway & Ingress",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.add_middleware(CorrelationMiddleware)

    app.state.container = GatewayContainer(
        settings=cfg,
        authenticator=authenticator,
        authorizer=authorizer,
        rate_limiter=limiter,
        validator=validator,
        primary_backend=primary,
        alternate_backend=alternate,
        backend_router=backend_router,
        logger=gw_logger,
        metrics=metrics,
    )

    @app.exception_handler(GatewayError)
    async def handle_gateway_error(request: Request, exc: GatewayError) -> JSONResponse:
        corr_id = getattr(request.state, "correlation_id", get_correlation_id())
        req_id = getattr(request.state, "request_id", corr_id)
        return error_to_http_response(exc, correlation_id=corr_id, request_id=req_id)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        corr_id = getattr(request.state, "correlation_id", get_correlation_id())
        gw_logger.emit("ERROR", "unhandled_exception", error_type=type(exc).__name__)
        fallback = GatewayError(
            status_code=500,
            error_code="INTERNAL_GATEWAY_ERROR",
            message="An internal gateway error occurred",
            retryable=False,
        )
        return error_to_http_response(fallback, correlation_id=corr_id, request_id=corr_id)

    app.include_router(
        create_router(
            settings=cfg,
            authenticator=authenticator,
            authorizer=authorizer,
            rate_limiter=limiter,
            validator=validator,
            backend_router=backend_router,
            logger=gw_logger,
            metrics=metrics,
        )
    )
    return app


app = create_app()

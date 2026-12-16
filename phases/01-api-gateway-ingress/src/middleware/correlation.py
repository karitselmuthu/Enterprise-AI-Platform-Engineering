"""Correlation ID propagation and context management."""

import re
from contextvars import ContextVar
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

CORRELATION_HEADER = "X-Correlation-ID"
_SAFE_CORRELATION_RE = re.compile(r"^[a-zA-Z0-9._-]{1,64}$")
_correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="")


def get_correlation_id() -> str:
    """Return the active correlation ID for the current execution context."""
    current = _correlation_id_ctx.get()
    return current or str(uuid4())


def resolve_correlation_id(inbound_value: str | None) -> str:
    """Preserve a safe inbound correlation ID or generate a fresh UUIDv4."""
    if inbound_value:
        candidate = inbound_value.strip()
        if _SAFE_CORRELATION_RE.fullmatch(candidate):
            return candidate
    return str(uuid4())


class CorrelationMiddleware(BaseHTTPMiddleware):
    """Attach a guaranteed X-Correlation-ID to request state and HTTP responses."""

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[override]
        correlation_id = resolve_correlation_id(request.headers.get(CORRELATION_HEADER))
        request.state.correlation_id = correlation_id
        token = _correlation_id_ctx.set(correlation_id)
        try:
            response = await call_next(request)
        finally:
            _correlation_id_ctx.reset(token)
        response.headers[CORRELATION_HEADER] = correlation_id
        return response

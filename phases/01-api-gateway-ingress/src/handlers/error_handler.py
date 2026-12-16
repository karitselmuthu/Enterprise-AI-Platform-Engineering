"""Centralized gateway error hierarchy and HTTP error response builder."""

from application.models import GatewayErrorEnvelope
from fastapi.responses import JSONResponse


class GatewayError(Exception):
    """Base exception mapped to a standardized GatewayErrorEnvelope."""

    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        retryable: bool = False,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.retryable = retryable
        self.headers = headers or {}


class AuthenticationError(GatewayError):
    """Raised when JWT authentication fails (401) or provider is down."""

    def __init__(
        self,
        message: str = "Authentication failed",
        error_code: str = "UNAUTHORIZED",
        status_code: int = 401,
    ) -> None:
        super().__init__(status_code=status_code, error_code=error_code, message=message)


class AuthorizationError(GatewayError):
    """Raised when caller lacks required role or scope (403)."""

    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(status_code=403, error_code="FORBIDDEN", message=message)


class RateLimitError(GatewayError):
    """Raised when client exceeds throttling limit (429)."""

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            message=f"Rate limit exceeded; retry after {retry_after_seconds}s",
            retryable=True,
            headers={"Retry-After": str(retry_after_seconds)},
        )


class ValidationGatewayError(GatewayError):
    """Raised on invalid headers, malformed JSON, oversized payloads, or schema errors."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "VALIDATION_ERROR",
    ) -> None:
        super().__init__(status_code=status_code, error_code=error_code, message=message)


class BackendUnavailableError(GatewayError):
    """Raised when downstream backend is unreachable or unhealthy (503)."""

    def __init__(self, message: str = "Downstream backend unavailable") -> None:
        super().__init__(
            status_code=503,
            error_code="BACKEND_UNAVAILABLE",
            message=message,
            retryable=True,
        )


class BackendTimeoutError(GatewayError):
    """Raised when downstream backend exceeds timeout budget (504)."""

    def __init__(self, message: str = "Downstream backend timed out") -> None:
        super().__init__(
            status_code=504,
            error_code="BACKEND_TIMEOUT",
            message=message,
            retryable=True,
        )


def error_to_http_response(
    error: GatewayError,
    correlation_id: str,
    request_id: str | None = None,
) -> JSONResponse:
    """Convert any GatewayError into a canonical JSONResponse."""
    envelope = GatewayErrorEnvelope(
        request_id=request_id or correlation_id,
        correlation_id=correlation_id,
        error_code=error.error_code,
        message=error.message,
        retryable=error.retryable,
    )
    headers = {"X-Correlation-ID": correlation_id, **error.headers}
    return JSONResponse(
        status_code=error.status_code,
        content=envelope.model_dump(mode="json"),
        headers=headers,
    )

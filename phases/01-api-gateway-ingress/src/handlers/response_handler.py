"""Consistent API success response builder."""

from typing import Any, Literal

from application.models import GatewayResponse
from fastapi.responses import JSONResponse


def build_success_response(
    request_id: str,
    correlation_id: str,
    status: Literal["accepted", "completed", "degraded", "rejected", "validated"],
    data: dict[str, Any],
    http_status: int = 200,
) -> JSONResponse:
    """Return a canonical GatewayResponse with X-Correlation-ID header."""
    envelope = GatewayResponse(
        request_id=request_id,
        correlation_id=correlation_id,
        status=status,
        data=data,
    )
    return JSONResponse(
        status_code=http_status,
        content=envelope.model_dump(mode="json"),
        headers={"X-Correlation-ID": correlation_id},
    )

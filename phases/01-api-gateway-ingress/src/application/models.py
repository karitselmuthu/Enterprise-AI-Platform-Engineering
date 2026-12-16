"""Typed Pydantic models for Phase 01 API Gateway contracts."""

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

AllowedCategory = Literal[
    "access-request",
    "knowledge-query",
    "incident-triage",
    "deployment-approval",
]


class GatewayRequest(BaseModel):
    """Inbound service request matching contracts/request.schema.json."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "request_id": "req-local-001",
                "tenant_id": "acme-fin",
                "actor_id": "analyst-01",
                "category": "knowledge-query",
                "payload": {"question": "What is the gateway SLA?"},
            }
        },
    )

    request_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=64)
    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    actor_id: str = Field(..., min_length=1, max_length=64)
    category: AllowedCategory
    payload: dict[str, Any]


class GatewayResponse(BaseModel):
    """Standardized response envelope matching contracts/response.schema.json."""

    model_config = ConfigDict(extra="forbid")

    request_id: str
    correlation_id: str
    status: Literal["accepted", "completed", "degraded", "rejected", "validated"]
    layer: str = "01-api-gateway-ingress"
    data: dict[str, Any] = Field(default_factory=dict)
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class GatewayErrorEnvelope(BaseModel):
    """Standardized error envelope matching contracts/error.schema.json."""

    model_config = ConfigDict(extra="forbid")

    request_id: str
    correlation_id: str
    error_code: str
    message: str
    retryable: bool = False
    layer: str = "01-api-gateway-ingress"


class HealthStatus(BaseModel):
    """Health and readiness probe payload."""

    service: str
    status: Literal["ok", "ready", "not_ready"]
    correlation_id: str
    checks: dict[str, str] = Field(default_factory=dict)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class MetricsSnapshot(BaseModel):
    """Operational metrics snapshot returned by GET /metrics."""

    service: str = "01-api-gateway-ingress"
    total_requests: int
    status_counts: dict[str, int]
    route_counts: dict[str, int]
    error_counts: dict[str, int]
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float

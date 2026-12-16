"""Canonical cross-layer contracts."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ServiceRequest(BaseModel):
    """Standard request envelope accepted by the reference app and platform layers."""

    request_id: str = Field(default_factory=lambda: str(uuid4()))
    tenant_id: str = Field(..., min_length=1, max_length=64)
    actor_id: str = Field(..., min_length=1, max_length=64)
    category: str = Field(..., min_length=1, max_length=64)
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ServiceResponse(BaseModel):
    """Standard response envelope returned across platform layers."""

    request_id: str
    status: str = Field(..., pattern="^(accepted|completed|degraded|rejected)$")
    layer: str
    data: dict[str, Any] = Field(default_factory=dict)
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ErrorEnvelope(BaseModel):
    """Uniform error contract for negative, edge-case, and failover paths."""

    request_id: str
    error_code: str
    message: str
    retryable: bool = False
    layer: str


class PhaseHealth(BaseModel):
    """Health report structure emitted by each phase layer."""

    phase: str
    healthy: bool
    dependencies: dict[str, str] = Field(default_factory=dict)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

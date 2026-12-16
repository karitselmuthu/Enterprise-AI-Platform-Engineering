"""Pydantic models for Phase 02 Compute & Runtime tasks and probes."""

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

LifecycleState = Literal["starting", "ready", "draining", "unhealthy", "stopped"]


class TaskRequest(BaseModel):
    """Inbound task payload executed by the compute runtime."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "task_id": "rt-local-001",
                "tenant_id": "acme-fin",
                "actor_id": "local-dev",
                "category": "knowledge-query",
                "payload": {"question": "Check runtime health"},
                "simulated_duration_seconds": 0.0,
            }
        },
    )

    task_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=64)
    tenant_id: str = Field(..., min_length=1, max_length=64)
    actor_id: str = Field(..., min_length=1, max_length=64)
    category: Literal[
        "access-request",
        "knowledge-query",
        "incident-triage",
        "deployment-approval",
    ]
    payload: dict[str, Any] = Field(default_factory=dict)
    simulated_duration_seconds: float = Field(default=0.0, ge=0.0, le=30.0)


class TaskResult(BaseModel):
    """Standardized output produced by a runtime task execution."""

    task_id: str
    instance_id: str
    status: Literal["completed", "rejected"]
    reference_status: str
    duration_ms: float
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ProbeStatus(BaseModel):
    """Response schema for /health and /ready probes."""

    service: str
    instance_id: str
    state: LifecycleState
    healthy: bool
    ready: bool
    reason: str = "ok"
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RuntimeStatus(BaseModel):
    """Operational metrics and resource snapshot for GET /runtime/status."""

    service: str
    instance_id: str
    pid: int
    state: LifecycleState
    uptime_seconds: float
    in_flight_tasks: int
    completed_tasks: int
    rejected_tasks: int
    failed_tasks: int
    max_concurrent_tasks: int
    rss_memory_mb: float
    memory_limit_mb: int
    graceful_shutdown_completed: bool

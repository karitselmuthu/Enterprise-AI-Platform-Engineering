"""Typed Pydantic contracts and Swagger examples for Phase 05 Messaging & Events."""

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

EventType = Literal[
    "service.requested",
    "workflow.task.dispatched",
    "state.checkpoint.saved",
    "notification.dispatch",
]


class EventEnvelope(BaseModel):
    """Canonical event payload delivered through the messaging broker."""

    model_config = ConfigDict(extra="forbid")

    message_id: str = Field(default_factory=lambda: str(uuid4()))
    idempotency_key: str = Field(..., min_length=1, max_length=64)
    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    event_type: EventType
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = Field(default=None, max_length=64)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PublishMessageRequest(BaseModel):
    """Request to publish one (or intentional duplicate copies) of an event."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "event_type": "workflow.task.dispatched",
                "idempotency_key": "msg-local-001",
                "payload": {"task": "notify-requester", "order_id": "ORD-100"},
                "correlation_id": "corr-local-001",
                "duplicate_count": 1,
                "delay_seconds": 0.0,
                "simulate_transient_failures": 0,
                "simulate_poison": False,
                "simulate_crash_before_ack": False,
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    event_type: EventType
    idempotency_key: str = Field(..., min_length=1, max_length=64)
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = Field(default=None, max_length=64)
    duplicate_count: int = Field(default=1, ge=1, le=10)
    delay_seconds: float = Field(default=0.0, ge=0.0, le=30.0)
    simulate_transient_failures: int = Field(default=0, ge=0, le=10)
    simulate_poison: bool = Field(default=False)
    simulate_crash_before_ack: bool = Field(default=False)


class ConsumeRequest(BaseModel):
    """Poll parameters for triggering consumer batch processing."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"max_messages": 10}},
    )

    max_messages: int = Field(default=10, ge=1, le=50)


class ReplayDlqRequest(BaseModel):
    """Parameters to replay quarantined messages from DLQ back to main queue."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"max_messages": 10, "clear_faults": True}},
    )

    max_messages: int = Field(default=10, ge=1, le=50)
    clear_faults: bool = Field(default=True)


class PublishResult(BaseModel):
    """Result returned after enqueuing event deliveries."""

    published_message_ids: list[str]
    idempotency_key: str
    queue_name: str
    enqueued_count: int


class ConsumeItemResult(BaseModel):
    """Outcome for a single received message attempt."""

    message_id: str
    idempotency_key: str
    receive_count: int
    outcome: Literal[
        "PROCESSED",
        "DUPLICATE_SKIPPED",
        "RETRY_REQUEUED",
        "CRASHED_BEFORE_ACK",
        "MOVED_TO_DLQ",
    ]
    worker_used: str = "primary-consumer"
    failover_used: bool = False
    detail: str = ""


class ConsumeBatchResult(BaseModel):
    """Summary of one consumer poll cycle."""

    received: int
    outcomes: list[ConsumeItemResult]
    total_business_outcomes: int


class ReplayResult(BaseModel):
    """Summary returned by POST /dlq/replay."""

    replayed_count: int
    replayed_message_ids: list[str]


class QueueMetrics(BaseModel):
    """Queue depth, DLQ depth, and idempotent outcome telemetry."""

    service: str = "05-messaging-events"
    ready_depth: int
    inflight_depth: int
    dlq_depth: int
    business_outcomes_applied: int
    duplicates_prevented: int


class ProbeStatus(BaseModel):
    """Liveness and readiness probe payload."""

    service: str
    status: Literal["ok", "ready", "not_ready"]
    checks: dict[str, str] = Field(default_factory=dict)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

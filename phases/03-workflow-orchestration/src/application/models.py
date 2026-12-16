"""Typed Pydantic contracts and Swagger examples for Phase 03 Workflow Orchestration."""

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

WORKFLOW_STEPS: tuple[str, ...] = ("receive", "validate", "process", "verify", "complete")

WorkflowStep = Literal["receive", "validate", "process", "verify", "complete"]
AllowedCategory = Literal[
    "knowledge-query",
    "incident-triage",
    "access-request",
    "deployment-approval",
]
WorkflowStatus = Literal[
    "PENDING",
    "RUNNING",
    "PAUSED",
    "INTERRUPTED",
    "SUCCEEDED",
    "FAILED",
    "TIMED_OUT",
    "CANCELLED",
]
TERMINAL_STATUSES: frozenset[str] = frozenset({"SUCCEEDED", "FAILED", "TIMED_OUT", "CANCELLED"})


class StartExecutionRequest(BaseModel):
    """Input payload to start or deduplicate a 5-step workflow execution."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "actor_id": "wf-operator-01",
                "category": "knowledge-query",
                "payload": {"question": "Summarize architecture SLA"},
                "idempotency_key": "wf-local-001",
                "pause_after_step": None,
                "simulate_transient_failures": 0,
                "simulate_permanent_error": False,
                "simulate_malformed_output": False,
                "simulate_step_delay_seconds": 0.0,
                "simulate_primary_unavailable": False,
            }
        },
    )

    execution_id: str = Field(default_factory=lambda: f"exec-{uuid4().hex[:10]}", min_length=3)
    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    actor_id: str = Field(..., min_length=1, max_length=64)
    category: AllowedCategory
    payload: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=64)
    pause_after_step: WorkflowStep | None = Field(default=None)
    simulate_transient_failures: int = Field(default=0, ge=0, le=5)
    simulate_permanent_error: bool = Field(default=False)
    simulate_malformed_output: bool = Field(default=False)
    simulate_step_delay_seconds: float = Field(default=0.0, ge=0.0, le=10.0)
    simulate_primary_unavailable: bool = Field(default=False)


class ResumeExecutionRequest(BaseModel):
    """Optional overrides when resuming a PAUSED or INTERRUPTED workflow."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "clear_pause": True,
                "override_transient_failures": 0,
                "override_step_delay_seconds": 0.0,
            }
        },
    )

    clear_pause: bool = Field(default=True)
    override_transient_failures: int | None = Field(default=None, ge=0, le=5)
    override_step_delay_seconds: float | None = Field(default=None, ge=0.0, le=10.0)


class StateTransitionEvent(BaseModel):
    """Single immutable audit event recorded during workflow state changes."""

    sequence: int
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    step: str
    event_type: str
    status: WorkflowStatus
    attempt: int = 1
    detail: str = ""


class ExecutionDetail(BaseModel):
    """Full workflow state, checkpoint index, step outputs, and transition history."""

    execution_id: str
    status: WorkflowStatus
    tenant_id: str
    actor_id: str
    category: AllowedCategory
    idempotency_key: str | None = None
    deduplicated: bool = False
    current_step: str | None = None
    next_step_index: int = 0
    completed_steps: list[str] = Field(default_factory=list)
    step_outputs: dict[str, dict[str, Any]] = Field(default_factory=dict)
    retry_counts: dict[str, int] = Field(default_factory=dict)
    failover_used: bool = False
    error_code: str | None = None
    error_message: str | None = None
    history: list[StateTransitionEvent] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ExecutionSummary(BaseModel):
    """Compact summary returned when listing workflow executions."""

    execution_id: str
    status: WorkflowStatus
    tenant_id: str
    category: AllowedCategory
    next_step_index: int
    completed_steps: list[str]
    updated_at: datetime


class ProbeStatus(BaseModel):
    """Liveness and readiness probe payload."""

    service: str
    status: Literal["ok", "ready", "not_ready"]
    checks: dict[str, str] = Field(default_factory=dict)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class OrchestratorMetrics(BaseModel):
    """Operational metrics snapshot for Phase 03 observability."""

    service: str = "03-workflow-orchestration"
    total_executions: int
    status_counts: dict[str, int]
    total_retries: int
    failover_executions: int

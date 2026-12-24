"""Typed Pydantic contracts and Swagger examples for Phase 09 Agent Runtime & Tools."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

RunStatus = Literal[
    "COMPLETED",
    "AWAITING_APPROVAL",
    "INTERRUPTED",
    "REJECTED",
    "STOPPED_LOOP_LIMIT",
    "FAILED",
]
ActionType = Literal["CALL_TOOL", "FINAL_ANSWER"]


class PlannedAction(BaseModel):
    """Structured next-step instruction returned by the planner."""

    action_type: ActionType
    tool_name: str | None = None
    args: dict[str, Any] = Field(default_factory=dict)
    answer_text: str | None = None


class StartAgentRunRequest(BaseModel):
    """Request to start a bounded iterative agent run."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "goal": "Check ticket INC-1042 and compute SLA credit for downtime.",
                "max_steps": 6,
                "max_tool_calls": 5,
                "planned_steps": None,
                "simulate_tool_timeout": False,
                "simulate_malformed_tool_output": False,
                "interrupt_after_step": None,
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    goal: str = Field(..., min_length=2, max_length=2000)
    max_steps: int | None = Field(default=None, ge=1, le=20)
    max_tool_calls: int | None = Field(default=None, ge=0, le=20)
    planned_steps: list[PlannedAction] | None = Field(default=None)
    simulate_tool_timeout: bool = Field(default=False)
    simulate_malformed_tool_output: bool = Field(default=False)
    interrupt_after_step: int | None = Field(default=None, ge=1, le=10)
    allowed_tools: list[str] | None = Field(
        default=None,
        max_length=50,
        description="Tools the caller's role may use. Null applies no role limit.",
    )


class ApprovalDecisionRequest(BaseModel):
    """Human operator approval or rejection for a paused consequential tool action."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "approved": True,
                "reviewer_id": "oncall-lead-01",
                "reason": "Verified capacity need during traffic surge",
            }
        },
    )

    approved: bool
    reviewer_id: str = Field(..., min_length=2, max_length=64)
    reason: str | None = Field(default=None, max_length=256)


class PendingAction(BaseModel):
    """Serialized consequential tool call waiting for explicit approval."""

    step_index: int
    tool_name: str
    args: dict[str, Any]
    risk_level: Literal["low", "high"]


class AgentStepTrace(BaseModel):
    """Observable record of one iteration inside the agent loop."""

    step_index: int
    action_type: ActionType
    tool_name: str | None = None
    args: dict[str, Any] = Field(default_factory=dict)
    observation: dict[str, Any] = Field(default_factory=dict)
    status: str


class AgentRunResponse(BaseModel):
    """Full inspectable state and trace for an agent run."""

    run_id: str
    tenant_id: str
    goal: str
    status: RunStatus
    steps_executed: int
    tool_calls_executed: int
    final_answer: str | None = None
    pending_action: PendingAction | None = None
    error_code: str | None = None
    trace: list[AgentStepTrace]
    latency_ms: float


class ToolInfo(BaseModel):
    """Registered synthetic tool catalog entry."""

    name: str
    description: str
    risk_level: Literal["low", "high"]
    requires_approval: bool
    input_fields: list[str]


class AgentMetrics(BaseModel):
    """Operational telemetry exposed at GET /metrics."""

    planner_available: bool
    registered_tools: int
    runs_total: int
    completed_runs: int
    awaiting_approval_runs: int
    rejected_runs: int
    interrupted_runs: int
    stopped_loop_limit_runs: int
    failed_runs: int
    total_tool_calls: int


class ProbeStatus(BaseModel):
    """Standard liveness and readiness envelope."""

    service: str
    status: str
    checks: dict[str, str]

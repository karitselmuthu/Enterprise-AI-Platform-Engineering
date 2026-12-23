"""Pydantic request and response models with Swagger examples for Phase 15 Gate F."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class IssueInput(BaseModel):
    """Issue record submitted to Work Intake triage."""

    id: str = Field(..., min_length=1, max_length=32)
    title: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=4000)
    acceptance: str = Field(default="", max_length=2000)
    scope: str = Field(default="", max_length=500)
    dependencies: list[str] = Field(default_factory=list)
    requester: str = Field(default="", max_length=128)
    open_questions: list[str] = Field(default_factory=list)


class SdlcTriageRequest(BaseModel):
    """Run Work Intake triage stages (import -> readiness -> ordering.py prioritize -> scope)."""

    tenant_id: str = Field(default="acme-fin", min_length=1, max_length=64)
    actor_id: str = Field(default="sdlc-lead-01", min_length=1, max_length=64)
    role: str = Field(default="analyst", min_length=1, max_length=32)
    issues: list[IssueInput] = Field(..., min_length=1)
    proposed_rows: list[list[str]] = Field(default_factory=list)
    sre_followups: list[dict[str, Any]] = Field(default_factory=list)
    expected_register_sha256: str | None = Field(default=None, max_length=64)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "actor_id": "sdlc-lead-01",
                "role": "analyst",
                "issues": [
                    {
                        "id": "SHOP-1",
                        "title": "Guest checkout",
                        "description": (
                            "Let visitors buy without an account using email and card."
                        ),
                        "acceptance": "Visitor can pay without an account; receipt arrives in 60s.",
                        "scope": "Checkout page only",
                        "dependencies": [],
                        "requester": "Head of Growth",
                    },
                    {
                        "id": "SHOP-2",
                        "title": "Saved carts",
                        "description": "Keep a signed-in customer cart across devices for 30 days.",
                        "acceptance": "Cart survives sign-out; cart expires after 30 days.",
                        "scope": "Cart service only",
                        "dependencies": ["SHOP-1"],
                        "requester": "Head of Growth",
                    },
                ],
                "proposed_rows": [
                    ["1", "SHOP-2", "Start now", "High retention impact", "SHOP-1", "-"],
                    ["2", "SHOP-1", "Start now", "Checkout foundation", "none", "-"],
                ],
                "correlation_id": "corr-gate-f-triage-001",
            }
        }
    )


class SdlcTriageResponse(BaseModel):
    """Result from Work Intake triage with code-owned ordering corrections."""

    correlation_id: str
    status: Literal["COMPLETED", "DENIED", "FAILED"]
    reason_code: str
    register_sha256: str = ""
    readiness_scores: dict[str, int] = Field(default_factory=dict)
    readiness_status: dict[str, str] = Field(default_factory=dict)
    ordered_rows: list[list[str]] = Field(default_factory=list)
    corrections_by_code: list[str] = Field(default_factory=list)
    repair_needed: bool = False
    approved_scope: list[str] = Field(default_factory=list)
    triage_plan_md: str = ""


class SdlcExecuteRequest(BaseModel):
    """Execute complete closed-loop AI SDLC pipeline across Phases 01-14."""

    tenant_id: str = Field(default="acme-fin", min_length=1, max_length=64)
    actor_id: str = Field(default="sdlc-lead-01", min_length=1, max_length=64)
    role: str = Field(default="analyst", min_length=1, max_length=32)
    release_target: str = Field(default="service-request-v1.5.0", min_length=1, max_length=64)
    issues: list[IssueInput] = Field(..., min_length=1)
    proposed_rows: list[list[str]] = Field(default_factory=list)
    sre_followups: list[dict[str, Any]] = Field(default_factory=list)
    approve_release: bool = True
    simulated_eval_score: float | None = Field(default=None, ge=0.0, le=1.0)
    simulate_invalid_jwt: bool = False
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "actor_id": "sdlc-lead-01",
                "role": "analyst",
                "release_target": "service-request-v1.5.0",
                "issues": [
                    {
                        "id": "SHOP-1",
                        "title": "Guest checkout",
                        "description": (
                            "Let visitors buy without an account using email and card."
                        ),
                        "acceptance": "Visitor can pay without an account; receipt arrives in 60s.",
                        "scope": "Checkout page only",
                        "dependencies": [],
                        "requester": "Head of Growth",
                    },
                    {
                        "id": "SHOP-2",
                        "title": "Saved carts",
                        "description": "Keep a signed-in customer cart across devices for 30 days.",
                        "acceptance": "Cart survives sign-out; cart expires after 30 days.",
                        "scope": "Cart service only",
                        "dependencies": ["SHOP-1"],
                        "requester": "Head of Growth",
                    },
                ],
                "proposed_rows": [
                    ["1", "SHOP-2", "Start now", "High value", "SHOP-1", "-"],
                    ["2", "SHOP-1", "Start now", "Prerequisite checkout", "none", "-"],
                ],
                "approve_release": True,
                "correlation_id": "corr-gate-f-demo-001",
            }
        }
    )


class SdlcExecuteResponse(BaseModel):
    """Consolidated Gate F execution evidence across Phases 01-14."""

    correlation_id: str
    status: Literal["COMPLETED", "AWAITING_APPROVAL", "DENIED", "BLOCKED", "FAILED"]
    reason_code: str
    stages_executed: list[str] = Field(default_factory=list)
    approved_scope: list[str] = Field(default_factory=list)
    corrections_by_code: list[str] = Field(default_factory=list)
    repair_needed: bool = False
    routed_model: str | None = None
    eval_score: float = 0.0
    eval_passed: bool = False
    release_status: str = "NONE"
    dr_region: str = "us-east-1"
    total_cost_usd: float = 0.0
    sanitized_summary: str = ""
    latency_ms: float = 0.0


class SdlcIncidentReviewRequest(BaseModel):
    """Record SRE incident review and route follow-up action back to Work Intake (--sre-review)."""

    tenant_id: str = Field(default="acme-fin", min_length=1, max_length=64)
    incident_id: str = Field(default="INC-2048", min_length=1, max_length=64)
    summary: str = Field(..., min_length=5, max_length=1000)
    impacted_phase: str = Field(default="08-model-inference-routing", min_length=1, max_length=64)
    follow_up_title: str = Field(..., min_length=3, max_length=200)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "incident_id": "INC-2048",
                "summary": "Primary inference model latency spike triggered fallback chain.",
                "impacted_phase": "08-model-inference-routing",
                "follow_up_title": "Add automated circuit-breaker threshold alert for balanced-std",
                "correlation_id": "corr-gate-f-sre-001",
            }
        }
    )


class SdlcIncidentReviewResponse(BaseModel):
    """Demonstrates SRE -> Triage feedback loop gating incomplete follow-ups."""

    correlation_id: str
    incident_id: str
    followup_issue_id: str
    readiness_status: str
    triage_decision: str
    in_approved_scope: bool
    event_status: str
    corrections_by_code: list[str] = Field(default_factory=list)


class ToggleSdlcFaultRequest(BaseModel):
    """STATE-MUTATING FAULT INJECTION: toggle Gate F platform, storage, IAM, or eval faults."""

    target_phase: Literal["08", "10", "11", "12", "13", "eval", "s3", "codebuild", "iam"]
    fault_active: bool

    model_config = ConfigDict(
        json_schema_extra={"example": {"target_phase": "eval", "fault_active": False}}
    )


class SdlcStatusResponse(BaseModel):
    """Aggregate health, active faults, DR region, and FinOps summary."""

    status: Literal["ready", "degraded"]
    mounted_phases: list[str]
    eval_regression_forced: bool
    dr_status: dict[str, Any]
    telemetry_metrics: dict[str, Any]
    finops_summary: dict[str, Any]

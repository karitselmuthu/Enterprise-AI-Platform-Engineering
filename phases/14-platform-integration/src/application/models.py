"""Pydantic models with Swagger examples for Phase 14 Gate E platform runtime."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PlatformExecuteRequest(BaseModel):
    """End-to-end Gate E execution request crossing Phases 01-13."""

    tenant_id: str = Field(default="acme-fin", min_length=1, max_length=64)
    actor_id: str = Field(default="platform-analyst-01", min_length=1, max_length=64)
    role: str = Field(default="analyst", min_length=1, max_length=32)
    goal: str = Field(
        default="Check ticket INC-1042 and compute SLA credit.",
        min_length=1,
        max_length=2000,
    )
    prompt_text: str = Field(
        default="Verify SLA ticket INC-1042 using Gold SLA runbook.",
        min_length=1,
        max_length=10000,
    )
    tool_name: str = Field(default="lookup_ticket", min_length=1, max_length=64)
    data_classification: Literal["public", "internal", "restricted"] = "internal"
    document_query: str = Field(
        default="What are Gold SLA latency and audit logging guarantees?",
        min_length=1,
        max_length=1000,
    )
    correlation_id: str | None = Field(default=None, max_length=128)
    simulate_invalid_jwt: bool = False

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "actor_id": "platform-analyst-01",
                "role": "analyst",
                "goal": "Check ticket INC-1042 and compute SLA credit.",
                "prompt_text": "Verify SLA ticket INC-1042 using Gold SLA runbook.",
                "tool_name": "lookup_ticket",
                "data_classification": "internal",
                "document_query": "What are Gold SLA latency and audit logging guarantees?",
                "correlation_id": "corr-gate-e-demo-001",
                "simulate_invalid_jwt": False,
            }
        }
    )


class PlatformExecuteResponse(BaseModel):
    """Consolidated response proving execution across Phases 01-13."""

    correlation_id: str
    status: Literal["COMPLETED", "DENIED", "FAILED"]
    reason_code: str
    final_answer: str
    sanitized_output: str
    workflow_status: str | None = None
    state_version: int = 0
    cache_hit: bool = False
    routed_model: str | None = None
    eval_score: float = 0.0
    eval_passed: bool = False
    dr_region: str = "us-east-1"
    total_cost_usd: float = 0.0
    layers_executed: list[str] = Field(default_factory=list)
    latency_ms: float = 0.0


class TogglePlatformFaultRequest(BaseModel):
    """STATE-MUTATING FAULT INJECTION: toggle outages in composed layers."""

    target_phase: Literal["08", "10", "11", "12", "13"]
    fault_active: bool

    model_config = ConfigDict(
        json_schema_extra={"example": {"target_phase": "08", "fault_active": False}}
    )


class PlatformStatusResponse(BaseModel):
    """Live health and telemetry summary across all composed platform layers."""

    status: Literal["ready", "degraded"]
    mounted_phases: list[str]
    dr_status: dict[str, Any]
    telemetry_metrics: dict[str, Any]
    finops_summary: dict[str, Any]

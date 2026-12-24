"""Pydantic models with Swagger examples for Phase 11 Observability & Evaluation."""

import time
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TraceEventRequest(BaseModel):
    """Telemetry span event submitted from any platform layer."""

    correlation_id: str = Field(..., min_length=1, max_length=128)
    layer: str = Field(..., min_length=1, max_length=64)
    operation: str = Field(..., min_length=1, max_length=64)
    status: Literal["OK", "DENIED", "ERROR"] = "OK"
    latency_ms: float = Field(..., ge=0.0, le=600000.0)
    start_offset_ms: float | None = Field(default=None, ge=0.0, le=600000.0)
    prompt_version: str = Field(default="prompt-v1.2", min_length=1, max_length=64)
    model_id: str | None = Field(default=None, max_length=64)
    attributes: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "correlation_id": "corr-p11-demo-001",
                "layer": "10-security-governance",
                "operation": "policies.evaluate",
                "status": "OK",
                "latency_ms": 4.2,
                "prompt_version": "prompt-v1.2",
                "model_id": "balanced-std",
                "attributes": {"role": "analyst", "effect": "ALLOW"},
            }
        }
    )


class TraceBatchRequest(BaseModel):
    """All span events of one request, submitted together to limit network calls."""

    events: list[TraceEventRequest] = Field(..., min_length=1, max_length=100)


class TraceRecord(BaseModel):
    """Sanitized and persisted trace record."""

    trace_id: str
    correlation_id: str
    layer: str
    operation: str
    status: Literal["OK", "DENIED", "ERROR"]
    latency_ms: float
    start_offset_ms: float | None = None
    recorded_at: float = Field(default_factory=time.time)
    prompt_version: str
    model_id: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    buffered: bool = False


class EvaluationRequest(BaseModel):
    """AI output quality and regression check payload."""

    correlation_id: str = Field(..., min_length=1, max_length=128)
    prompt_version: str = Field(..., min_length=1, max_length=64)
    answer_text: str = Field(..., max_length=20000)
    question_text: str = Field(default="", max_length=10000)
    grounded: bool = True
    latency_ms: float = Field(default=50.0, ge=0.0)
    status: Literal["OK", "DENIED", "ERROR"] = "OK"

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "correlation_id": "corr-p11-demo-001",
                "prompt_version": "prompt-v1.2",
                "answer_text": "Ticket INC-1042 verified against SLA runbook with valid status.",
                "grounded": True,
                "latency_ms": 42.0,
                "status": "OK",
            }
        }
    )


class EvaluationResult(BaseModel):
    """Deterministic quality evaluation verdict and regression gate."""

    eval_id: str
    correlation_id: str
    prompt_version: str
    eval_score: float
    passed: bool
    regression_detected: bool
    reasons: list[str] = Field(default_factory=list)


class ReviewCase(BaseModel):
    """Failed evaluation kept, with personal data masked, for a person to review.

    A reviewer decides what the right answer was and adds the case to the Phase 15 golden set.
    """

    eval_id: str
    correlation_id: str
    prompt_version: str
    question: str
    answer: str
    reasons: list[str]


class PromptVersionRequest(BaseModel):
    """Register a validated prompt version identifier."""

    version: str = Field(..., min_length=1, max_length=64)

    model_config = ConfigDict(json_schema_extra={"example": {"version": "prompt-v1.3"}})


class ExporterToggleRequest(BaseModel):
    """STATE-MUTATING FAULT INJECTION: simulate telemetry exporter outage/recovery."""

    exporter_outage: bool

    model_config = ConfigDict(json_schema_extra={"example": {"exporter_outage": False}})

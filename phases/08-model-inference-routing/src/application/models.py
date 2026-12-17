"""Typed Pydantic contracts and Swagger examples for Phase 08 Model Inference & Routing."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

TaskClass = Literal["classification", "summarization", "rag-qa", "reasoning"]
ModelTierId = Literal["fast-lite", "balanced-std", "reasoning-pro"]
FaultMode = Literal["ok", "unavailable", "throttled", "timeout", "malformed"]


class InferenceRequest(BaseModel):
    """Normalized request envelope accepted by the intelligent model router."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "task_class": "rag-qa",
                "prompt": "Summarize Gold SLA latency and audit log retention requirements.",
                "preferred_model": None,
                "max_tokens": 512,
                "allow_fallback": True,
                "context_chunks": [
                    "[sla-policy-2026@v1#0] Gold tier requires 200ms P95 latency and 365 day logs."
                ],
                "citations": [
                    {
                        "doc_id": "sla-policy-2026",
                        "doc_version": 1,
                        "chunk_id": "acme-fin:sla-policy-2026:v1:c000",
                        "source_uri": "s3://eaipe-phase07-documents-local/acme-fin/sla-policy-2026",
                        "score": 0.88,
                    }
                ],
                "rag_answered": True,
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    task_class: TaskClass = Field(default="rag-qa")
    prompt: str = Field(..., min_length=2, max_length=8000)
    preferred_model: ModelTierId | None = Field(default=None)
    max_tokens: int | None = Field(default=None, ge=16, le=8192)
    allow_fallback: bool | None = Field(default=None)
    context_chunks: list[str] = Field(default_factory=list)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    rag_answered: bool | None = Field(default=None)


class UsageRecord(BaseModel):
    """Normalized token and USD spend record captured for every request."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float


class AttemptOutcome(BaseModel):
    """Trace of a single model invocation attempt inside the router."""

    model_id: str
    status: str
    error_code: str | None = None


class InferenceResponse(BaseModel):
    """Provider-neutral completion response with routing, grounding, and usage metadata."""

    request_id: str
    tenant_id: str
    task_class: TaskClass
    requested_model: str
    routed_model: str
    model_version: str
    provider_name: str
    output_text: str
    abstained: bool
    abstention_reason: str | None = None
    citations: list[dict[str, Any]] = Field(default_factory=list)
    fallback_used: bool
    fallback_reason: str | None = None
    attempt_history: list[AttemptOutcome]
    usage: UsageRecord
    latency_ms: float


class ModelCatalogEntry(BaseModel):
    """Catalog summary for GET /models."""

    model_id: str
    version: str
    provider: str
    max_tokens_limit: int
    timeout_ms: float
    input_cost_per_1k_usd: float
    output_cost_per_1k_usd: float
    fault_mode: FaultMode
    available: bool


class ToggleProviderRequest(BaseModel):
    """Fault-injection control for simulating provider failures or restoring health."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"model_id": "reasoning-pro", "fault_mode": "ok"}},
    )

    model_id: ModelTierId
    fault_mode: FaultMode


class InferenceServiceMetrics(BaseModel):
    """Operational metrics exposed at GET /metrics."""

    available_models: int
    total_requests: int
    fallback_count: int
    abstention_count: int
    failed_requests: int
    total_tokens_consumed: int
    total_cost_usd: float


class ProbeStatus(BaseModel):
    """Standard liveness and readiness envelope."""

    service: str
    status: str
    checks: dict[str, str]

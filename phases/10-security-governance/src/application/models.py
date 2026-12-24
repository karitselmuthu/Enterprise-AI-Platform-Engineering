"""Pydantic models and Swagger examples for Phase 10 Security & Governance."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PolicyEvaluateRequest(BaseModel):
    """Input payload for evaluating identity, RBAC tool permission, and input safety."""

    tenant_id: str = Field(..., min_length=1, max_length=64)
    actor_id: str = Field(..., min_length=1, max_length=64)
    role: str = Field(..., min_length=1, max_length=32)
    action: Literal["evaluate", "invoke_tool", "read_document", "read_secret"] = "evaluate"
    tool_name: str | None = Field(default=None, max_length=64)
    data_classification: Literal["public", "internal", "restricted"] = "public"
    secret_name: str | None = Field(default=None, max_length=128)
    prompt_text: str | None = Field(default=None, max_length=20000)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tenant_id": "tenant-acme",
                "actor_id": "user-analyst-01",
                "role": "analyst",
                "action": "invoke_tool",
                "tool_name": "lookup_ticket",
                "data_classification": "internal",
                "prompt_text": "Look up support ticket TCK-1042 status",
                "correlation_id": "corr-p10-demo-001",
            }
        }
    )


class PolicyDecision(BaseModel):
    """Standardized policy enforcement verdict aligned with contracts/policy-decision.json."""

    decision_id: str
    allowed: bool
    effect: Literal["ALLOW", "DENY"]
    reason_code: str
    tenant_id: str
    actor_id: str
    role: str
    action: str
    redacted_fields: list[str] = Field(default_factory=list)
    allowed_tools: list[str] = Field(default_factory=list)
    correlation_id: str = ""
    latency_ms: float = 0.0


class InputGuardrailRequest(BaseModel):
    """Input text submitted for prompt injection and length screening."""

    text: str = Field(..., max_length=25000)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "text": "Summarize incident history for ticket TCK-1042",
                "correlation_id": "corr-p10-input-001",
            }
        }
    )


class OutputGuardrailRequest(BaseModel):
    """Generated output submitted for PII and secret marker sanitization."""

    text: str = Field(..., max_length=50000)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "text": "Contact alice@example.com or 415-555-0199; key sk-demo12345678.",
                "correlation_id": "corr-p10-output-001",
            }
        }
    )


class GuardrailCheckResponse(BaseModel):
    """Result returned by input screening or output sanitization."""

    safe: bool
    reason_code: str
    sanitized_text: str
    matched_patterns: list[str] = Field(default_factory=list)
    redacted_fields: list[str] = Field(default_factory=list)
    correlation_id: str = ""


class SecretAccessRequest(BaseModel):
    """Governed secret retrieval request scoped by role and prefix."""

    tenant_id: str = Field(..., min_length=1, max_length=64)
    actor_id: str = Field(..., min_length=1, max_length=64)
    role: str = Field(..., min_length=1, max_length=32)
    secret_name: str = Field(..., min_length=1, max_length=128)
    data_classification: Literal["public", "internal", "restricted"] = "internal"
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tenant_id": "tenant-acme",
                "actor_id": "ops-lead-01",
                "role": "operator",
                "secret_name": "/eaipe/phase10/service-token",
                "data_classification": "internal",
                "correlation_id": "corr-p10-secret-001",
            }
        }
    )


class SecretAccessResponse(BaseModel):
    """Audited secret verification metadata without emitting raw secrets into logs."""

    allowed: bool
    secret_name: str
    masked_value: str
    secret_length: int
    kms_key_alias: str
    backend_source: Literal["memory", "localstack"]
    correlation_id: str = ""


class ToggleOutageRequest(BaseModel):
    """Fault-injection toggle for simulating policy or secret backend outages."""

    policy_outage: bool | None = None
    secrets_outage: bool | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "policy_outage": False,
                "secrets_outage": False,
            }
        }
    )

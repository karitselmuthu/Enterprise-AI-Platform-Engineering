"""Contracts for Phase 16 End-to-End Failure & Resilience Validation."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

FaultScenario = Literal[
    "none",
    "transient_task_error",
    "exhausted_retries",
    "duplicate_request",
    "interrupted_execution",
    "artifact_storage_failure",
    "denied_access",
]

ExecutionState = Literal[
    "SUBMITTED",
    "VALIDATING",
    "EXECUTING",
    "PERSISTING_ARTIFACT",
    "COMPLETED",
    "INTERRUPTED",
    "FAILED",
]


class FaultDirective(BaseModel):
    """Test-only fault injection configuration scoped strictly to isolated validation runs."""

    scenario: FaultScenario = Field(default="none")
    fail_attempts: int = Field(default=1, ge=0, le=5)
    fault_source: Literal["test-config", "synthetic-fixture"] = Field(default="test-config")
    target_step: str | None = Field(default=None, max_length=64)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "scenario": "transient_task_error",
                "fail_attempts": 1,
                "fault_source": "test-config",
                "target_step": "ExecutePipelineTask",
            }
        }
    )


class ResilienceExecuteRequest(BaseModel):
    """Request entering API Gateway -> Lambda -> Step Functions using Phase 15 contract fields."""

    candidate_id: str = Field(..., min_length=1, max_length=64)
    prompt_version: str = Field(..., min_length=1, max_length=64)
    model_version: str = Field(..., min_length=1, max_length=64)
    idempotency_key: str = Field(..., min_length=1, max_length=128)
    artifact_payload: dict[str, Any] = Field(default_factory=dict)
    evaluation_metrics: dict[str, Any] | None = Field(default=None)
    auto_promote: bool = Field(default=False)
    caller_role: str = Field(default="release-operator", min_length=1, max_length=64)
    correlation_id: str | None = Field(default=None, max_length=128)
    fault_scenario: FaultScenario = Field(default="none")
    fault_config: FaultDirective | None = Field(default=None)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "candidate_id": "cand-resilience-v1",
                "prompt_version": "prompt-v1.6",
                "model_version": "balanced-std-v2",
                "idempotency_key": "idem-p16-happy-001",
                "artifact_payload": {
                    "entrypoint": "sdlc_agent.py",
                    "commit_sha": "8a886e2",
                },
                "evaluation_metrics": {
                    "eval_score": 0.90,
                    "groundedness": 0.92,
                    "latency_ms": 135.0,
                },
                "auto_promote": True,
                "caller_role": "release-operator",
                "correlation_id": "corr-p16-demo-001",
                "fault_scenario": "none",
            }
        }
    )


class ResumeExecutionRequest(BaseModel):
    """Resume an interrupted or recoverable failed execution from its DynamoDB checkpoint."""

    clear_faults: bool = Field(default=True)
    caller_role: str = Field(default="release-operator", min_length=1, max_length=64)
    reason: str = Field(
        default="Resume from persisted DynamoDB checkpoint", min_length=3, max_length=256
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "clear_faults": True,
                "caller_role": "release-operator",
                "reason": "Resume execution after transient interruption cleared",
            }
        }
    )


class FaultToggleRequest(BaseModel):
    """Enable or disable a test-only dependency fault across Phase 16 isolated adapters."""

    target: Literal["s3", "dynamodb", "task_transient", "access_denied"]
    fault_active: bool
    source: Literal["test-config", "synthetic-fixture"] = Field(default="test-config")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "target": "s3",
                "fault_active": False,
                "source": "test-config",
            }
        }
    )


class FaultScenarioSpec(BaseModel):
    """Documented specification for a controlled Phase 16 failure scenario."""

    scenario: FaultScenario
    trigger: str
    expected_state: ExecutionState
    recovery_behavior: str
    evidence_fields: list[str]


class ExecutionRecord(BaseModel):
    """Full DynamoDB/S3-backed state record for a resilience workflow execution."""

    execution_id: str
    candidate_id: str
    prompt_version: str
    model_version: str
    idempotency_key: str
    correlation_id: str
    payload_sha256: str
    state: ExecutionState
    attempts: int = 0
    max_retries: int = 2
    side_effect_count: int = 0
    recovered_via_retry: bool = False
    resumed_from_checkpoint: bool = False
    idempotent_replay: bool = False
    compensation_executed: bool = False
    artifact_written: bool = False
    s3_uri: str | None = None
    artifact_sha256: str | None = None
    reason_code: str = "EXECUTION_COMPLETED"
    last_error: str | None = None
    checkpoint: dict[str, Any] = Field(default_factory=dict)
    attempt_history: list[dict[str, Any]] = Field(default_factory=list)
    step_transitions: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

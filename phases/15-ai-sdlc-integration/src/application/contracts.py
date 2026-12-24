"""Canonical platform-side AI SDLC contracts for Phase 15 (mock/local validation)."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

RunState = Literal[
    "submitted",
    "building",
    "evaluating",
    "approved",
    "rejected",
    "promoted",
    "rolled_back",
    "failed",
]

BuildStatus = Literal["PENDING", "SUCCEEDED", "FAILED", "TIMED_OUT"]
EvalDecision = Literal["PASS", "FAIL", "ERROR"]
PromotionDecision = Literal["PENDING", "APPROVED", "BLOCKED", "PROMOTED", "ROLLED_BACK"]


class CandidateSubmissionRequest(BaseModel):
    """Receive a synthetic AI SDLC candidate for build, storage, evaluation, and promotion."""

    candidate_id: str = Field(..., min_length=1, max_length=64)
    prompt_version: str = Field(..., min_length=1, max_length=64)
    model_version: str = Field(..., min_length=1, max_length=64)
    idempotency_key: str = Field(..., min_length=1, max_length=128)
    artifact_payload: dict[str, Any] = Field(default_factory=dict)
    auto_promote: bool = Field(default=False)
    simulate_build_timeout: bool = Field(default=False)
    simulate_storage_unavailable: bool = Field(default=False)
    simulate_access_denied: bool = Field(default=False)
    simulate_malformed_artifact: bool = Field(default=False)
    simulate_promotion_failure: bool = Field(default=False)
    correlation_id: str | None = Field(default=None, max_length=128)

    # Unknown fields are refused so that nobody can submit their own evaluation scores.
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "candidate_id": "cand-v1-5-0",
                "prompt_version": "prompt-v1.5",
                "model_version": "balanced-std-v2",
                "idempotency_key": "idem-cand-v1-5-0",
                "artifact_payload": {
                    "entrypoint": "sdlc_agent.py",
                    "commit_sha": "abc1234",
                    "prompt_template": "Answer from the evidence only: {question}",
                },
                "auto_promote": True,
                "correlation_id": "corr-cand-demo-001",
            }
        }
    )


class BuildResult(BaseModel):
    """Output emitted by local/CodeBuild candidate builder."""

    build_id: str
    status: BuildStatus
    log_stream: str
    reason_code: str


class ArtifactManifest(BaseModel):
    """Immutable manifest tying a candidate version, build ID, checksum, and evidence."""

    manifest_id: str
    candidate_id: str
    prompt_version: str
    model_version: str
    build_id: str
    sha256_checksum: str
    s3_uri: str
    evaluation_evidence_uri: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class EvaluationReport(BaseModel):
    """Deterministic Gate F evaluation outcome against explicit thresholds."""

    decision: EvalDecision
    passed: bool
    score: float = 0.0
    latency_ms: float = 0.0
    groundedness: float = 0.0
    reason_code: str
    threshold_checks: dict[str, bool] = Field(default_factory=dict)
    cases_total: int = 0
    cases_passed: int = 0
    failed_cases: dict[str, str] = Field(default_factory=dict)
    regressed_cases: list[str] = Field(default_factory=list)
    compared_with: str | None = None


class PromotionRecord(BaseModel):
    """Explicit auditable record for promotion or rollback decisions."""

    candidate_id: str
    version_tag: str
    decision: PromotionDecision
    active_version: str
    previous_version: str | None = None
    approved_by: str | None = None
    rolled_back: bool = False
    reason_code: str
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class CandidateRunRecord(BaseModel):
    """Unified run status returned to callers and Phase 15 dashboards."""

    run_id: str
    candidate_id: str
    correlation_id: str
    prompt_version: str
    model_version: str
    state: RunState
    build_status: BuildStatus
    evaluation_result: EvaluationReport | None = None
    promotion_decision: PromotionDecision = "PENDING"
    active_version: str
    evidence_links: dict[str, str] = Field(default_factory=dict)
    manifest: ArtifactManifest | None = None
    reason_code: str
    validation_scope: str = "mock/local platform validation (live app & Ollama deferred)"


class PromoteCandidateRequest(BaseModel):
    """Promote an already-approved candidate version with explicit approval attribution."""

    candidate_id: str = Field(..., min_length=1, max_length=64)
    approved_by: str = Field(default="release-approver-01", min_length=1, max_length=64)
    simulate_promotion_failure: bool = Field(default=False)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "candidate_id": "cand-v1-5-0",
                "approved_by": "release-approver-01",
                "simulate_promotion_failure": False,
                "correlation_id": "corr-promote-001",
            }
        }
    )


class RollbackRequest(BaseModel):
    """Restore the active release version to the previous known-good candidate."""

    target_version: str | None = Field(default=None, max_length=64)
    reason: str = Field(
        default="Manual or automated promotion rollback", min_length=3, max_length=256
    )
    simulate_rollback_failure: bool = Field(default=False)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "target_version": None,
                "reason": "Health regression detected during promotion canary",
                "simulate_rollback_failure": False,
                "correlation_id": "corr-rollback-001",
            }
        }
    )

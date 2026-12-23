"""Controlled failure scenario catalog & test-config guard for Phase 16."""

from config.settings import PhaseSettings

from application.contracts import FaultScenario, FaultScenarioSpec


class FaultInjectionDisabledError(PermissionError):
    """Raised when fault injection is attempted outside test configuration or in production."""


FAILURE_SCENARIOS: dict[FaultScenario, FaultScenarioSpec] = {
    "transient_task_error": FaultScenarioSpec(
        scenario="transient_task_error",
        trigger="Test fixture sets transient_task_error (fail_attempts <= max_retries).",
        expected_state="COMPLETED",
        recovery_behavior=(
            "Step Functions Retry policy (IntervalSeconds=1, BackoffRate=2.0, MaxAttempts=2) "
            "re-invokes ExecutePipelineTask until success with zero duplicate idempotency locks."
        ),
        evidence_fields=["attempts", "attempt_history", "recovered_via_retry", "s3_uri"],
    ),
    "exhausted_retries": FaultScenarioSpec(
        scenario="exhausted_retries",
        trigger="Test fixture forces persistent TransientTaskError across max attempts.",
        expected_state="FAILED",
        recovery_behavior=(
            "Retry budget exhausts cleanly; Catch transitions to HandleRetriesExhausted -> "
            "compensate_fail persists FAILED (RETRIES_EXHAUSTED) in DynamoDB with zero S3 writes."
        ),
        evidence_fields=["state", "reason_code", "attempts", "last_error", "artifact_written"],
    ),
    "duplicate_request": FaultScenarioSpec(
        scenario="duplicate_request",
        trigger="Caller submits identical idempotency_key + payload after initial run committed.",
        expected_state="COMPLETED",
        recovery_behavior=(
            "DynamoDB idempotency lock prevents second execution; returns prior record "
            "with idempotent_replay=True and side_effect_count=1. Mismatches return 409."
        ),
        evidence_fields=["idempotent_replay", "side_effect_count", "execution_id", "s3_uri"],
    ),
    "interrupted_execution": FaultScenarioSpec(
        scenario="interrupted_execution",
        trigger="Test config raises InterruptedExecutionError after checkpoint saves.",
        expected_state="INTERRUPTED",
        recovery_behavior=(
            "DynamoDB stores checkpoint (completed_steps=['ValidateAndReserve', "
            "'ExecutePipelineTask']). Calling /resume finishes S3 write without repeating task."
        ),
        evidence_fields=["state", "checkpoint", "resumed_from_checkpoint", "side_effect_count"],
    ),
    "artifact_storage_failure": FaultScenarioSpec(
        scenario="artifact_storage_failure",
        trigger="Test config injects S3 StorageUnavailableError during PersistArtifactToS3.",
        expected_state="FAILED",
        recovery_behavior=(
            "Step Functions Catch routes to CompensateAndFail, sets compensation_executed=True "
            "and state=FAILED; after recovery, /resume writes S3 artifact safely."
        ),
        evidence_fields=[
            "state",
            "reason_code",
            "compensation_executed",
            "artifact_written",
            "s3_uri",
        ],
    ),
    "denied_access": FaultScenarioSpec(
        scenario="denied_access",
        trigger="Unauthorized caller_role or test IAM policy fault triggers AccessDeniedError.",
        expected_state="FAILED",
        recovery_behavior=(
            "Fail-closed with zero retries via HandleAccessDenied; records ACCESS_DENIED audit "
            "entry without exposing credentials or partial artifacts."
        ),
        evidence_fields=["state", "reason_code", "attempts", "artifact_written"],
    ),
}


def ensure_fault_allowed(
    *,
    settings: PhaseSettings,
    fault_scenario: FaultScenario,
    fault_source: str | None = None,
) -> None:
    """Enforce that controlled fault injection runs only when enabled by test configuration."""
    if fault_scenario == "none":
        return
    if settings.environment.lower() in {"prod", "production"}:
        raise FaultInjectionDisabledError(
            "FAULT_INJECTION_DISABLED: faults are strictly blocked in production environments"
        )
    if not settings.allow_fault_injection:
        raise FaultInjectionDisabledError(
            "FAULT_INJECTION_DISABLED: set ALLOW_FAULT_INJECTION=true via test configuration only"
        )
    if fault_source not in (None, "test-config", "synthetic-fixture"):
        raise FaultInjectionDisabledError(
            "FAULT_INJECTION_DISABLED: only test-config or synthetic-fixture permitted"
        )

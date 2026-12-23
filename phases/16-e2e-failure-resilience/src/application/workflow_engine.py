"""End-to-end resilience workflow orchestrator mirroring ASL Step Functions semantics."""

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

from config.settings import PhaseSettings
from handlers.aws_adapters import (
    AccessDeniedError,
    DuplicateIdempotencyError,
    InterruptedExecutionError,
    ResilienceAwsAdapter,
    StorageUnavailableError,
    TransientTaskError,
    compute_payload_sha256,
)

from application.contracts import ExecutionRecord, ResilienceExecuteRequest, ResumeExecutionRequest
from application.scenarios import ensure_fault_allowed

WORKFLOW_ASL_PATH = (
    Path(__file__).resolve().parents[2] / "workflows" / "resilience-workflow.asl.json"
)


class IdempotencyConflictError(ValueError):
    """Raised when an idempotency key collides with differing payload or in-flight state."""


class ExecutionNotFoundError(KeyError):
    """Raised when looking up an unknown execution_id."""


class NonRecoverableStateError(ValueError):
    """Raised when attempting to resume a terminal non-recoverable execution."""


class ResilienceWorkflowEngine:
    """Runs API Gateway -> Lambda -> Step Functions -> DynamoDB/S3 with Retry/Catch & Resume."""

    def __init__(self, *, settings: PhaseSettings, adapter: ResilienceAwsAdapter) -> None:
        self.settings = settings
        self.adapter = adapter
        self.asl_definition: dict[str, Any] = json.loads(WORKFLOW_ASL_PATH.read_text("utf-8"))
        self._last_requests: dict[str, ResilienceExecuteRequest] = {}

    def _run_from_step(
        self,
        record: ExecutionRecord,
        req: ResilienceExecuteRequest,
        *,
        resumed: bool,
    ) -> ExecutionRecord:
        record.step_transitions.append("StepFunctions:StartExecution")

        # 1. ValidateAndReserve
        if not (resumed and record.checkpoint.get("validated")):
            record.state = "VALIDATING"
            record.step_transitions.append("ValidateAndReserve")
            self.adapter.save_execution(record)
            if req.caller_role == "unauthorized-caller" or req.fault_scenario == "denied_access":
                return self._catch_access_denied(record, "caller lacks release execution role")
            record.checkpoint["validated"] = True
            self.adapter.save_execution(record)

        # 2. ExecutePipelineTask (with ASL Retry policy: MaxAttempts=2 after initial try)
        build_id = record.checkpoint.get("build_id")
        if not (resumed and record.checkpoint.get("task_completed") and build_id):
            build_id, terminal = self._execute_task_with_retry(record, req)
            if terminal is not None:
                return terminal

        # 3. PersistArtifactToS3 (with ASL Catch -> CompensateAndFail)
        artifact_key = f"phase16/{record.candidate_id}/{record.execution_id}/manifest.json"
        record.state = "PERSISTING_ARTIFACT"
        record.step_transitions.append("PersistArtifactToS3")
        self.adapter.save_execution(record)
        try:
            s3_uri, artifact_sha = self.adapter.put_artifact(
                key=artifact_key,
                payload={
                    "execution_id": record.execution_id,
                    "candidate_id": record.candidate_id,
                    "prompt_version": record.prompt_version,
                    "model_version": record.model_version,
                    "build_id": build_id,
                    "artifact_payload": req.artifact_payload,
                },
                simulate_storage_failure=(req.fault_scenario == "artifact_storage_failure"),
                simulate_access_denied=(req.fault_scenario == "denied_access"),
            )
        except AccessDeniedError as exc:
            return self._catch_access_denied(record, str(exc))
        except StorageUnavailableError as exc:
            return self._compensate_and_fail(record, "ARTIFACT_STORAGE_FAILURE", str(exc))

        record.artifact_written = True
        record.s3_uri = s3_uri
        record.artifact_sha256 = artifact_sha

        # 4. RecordFinalState
        record.state = "COMPLETED"
        record.reason_code = "EXECUTION_COMPLETED"
        record.last_error = None
        record.resumed_from_checkpoint = resumed
        record.step_transitions.append("RecordFinalState")
        self.adapter.save_execution(record)
        self.adapter.emit_log(
            execution_id=record.execution_id,
            correlation_id=record.correlation_id,
            idempotency_key=record.idempotency_key,
            step="RecordFinalState",
            state=record.state,
            reason_code=record.reason_code,
            details={"s3_uri": s3_uri, "attempts": record.attempts},
        )
        return record

    def _execute_task_with_retry(
        self, record: ExecutionRecord, req: ResilienceExecuteRequest
    ) -> tuple[str | None, ExecutionRecord | None]:
        max_attempts = 1 + self.settings.max_task_retries
        fail_attempts = req.fault_config.fail_attempts if req.fault_config else 1

        for attempt_idx in range(1, max_attempts + 1):
            record.attempts += 1
            attempt = record.attempts
            record.state = "EXECUTING"
            record.step_transitions.append(f"ExecutePipelineTask(attempt={attempt})")
            self.adapter.save_execution(record)
            try:
                should_transient = (
                    (req.fault_scenario == "transient_task_error" and attempt <= fail_attempts)
                    or req.fault_scenario == "exhausted_retries"
                    or self.adapter.fault_task_transient
                )
                if should_transient:
                    raise TransientTaskError(f"Transient failure on attempt {attempt}")

                build_id = f"cb-p16-{uuid.uuid4().hex[:8]}"
                record.side_effect_count += 1
                record.attempt_history.append({"attempt": attempt, "status": "SUCCEEDED"})
                if attempt > 1:
                    record.recovered_via_retry = True
                record.checkpoint = {
                    "validated": True,
                    "task_completed": True,
                    "build_id": build_id,
                    "completed_steps": ["ValidateAndReserve", "ExecutePipelineTask"],
                    "next_step": "PersistArtifactToS3",
                }
                self.adapter.save_execution(record)

                if req.fault_scenario == "interrupted_execution":
                    raise InterruptedExecutionError("Simulated process stop after task checkpoint")

                return build_id, None
            except TransientTaskError as exc:
                record.attempt_history.append({"attempt": attempt, "status": "TRANSIENT_ERROR"})
                record.last_error = str(exc)
                self.adapter.save_execution(record)
                self.adapter.emit_log(
                    execution_id=record.execution_id,
                    correlation_id=record.correlation_id,
                    idempotency_key=record.idempotency_key,
                    step="ExecutePipelineTask",
                    state=record.state,
                    reason_code="TRANSIENT_TASK_RETRY",
                    details={"attempt": attempt, "max_attempts": max_attempts},
                )
                if attempt_idx >= max_attempts:
                    return None, self._compensate_and_fail(record, "RETRIES_EXHAUSTED", str(exc))
            except InterruptedExecutionError as exc:
                record.state = "INTERRUPTED"
                record.reason_code = "EXECUTION_INTERRUPTED"
                record.last_error = str(exc)
                record.step_transitions.append("HandleInterrupted")
                self.adapter.save_execution(record)
                self.adapter.emit_log(
                    execution_id=record.execution_id,
                    correlation_id=record.correlation_id,
                    idempotency_key=record.idempotency_key,
                    step="HandleInterrupted",
                    state=record.state,
                    reason_code=record.reason_code,
                )
                return None, record

        return None, record

    def _compensate_and_fail(
        self, record: ExecutionRecord, reason_code: str, error_msg: str
    ) -> ExecutionRecord:
        record.state = "FAILED"
        record.reason_code = reason_code
        record.last_error = error_msg
        record.compensation_executed = True
        record.step_transitions.append("CompensateAndFail")
        self.adapter.save_execution(record)
        self.adapter.emit_log(
            execution_id=record.execution_id,
            correlation_id=record.correlation_id,
            idempotency_key=record.idempotency_key,
            step="CompensateAndFail",
            state=record.state,
            reason_code=reason_code,
            details={"last_error": error_msg},
        )
        return record

    def _catch_access_denied(self, record: ExecutionRecord, error_msg: str) -> ExecutionRecord:
        record.state = "FAILED"
        record.reason_code = "ACCESS_DENIED"
        record.last_error = error_msg
        record.attempts = max(record.attempts, 1)
        record.step_transitions.append("HandleAccessDenied")
        self.adapter.save_execution(record)
        self.adapter.emit_log(
            execution_id=record.execution_id,
            correlation_id=record.correlation_id,
            idempotency_key=record.idempotency_key,
            step="HandleAccessDenied",
            state=record.state,
            reason_code="ACCESS_DENIED",
        )
        return record

    def execute(self, req: ResilienceExecuteRequest) -> ExecutionRecord:
        """Accept API Gateway ingress request and execute resilient workflow once per key."""
        fault_source = req.fault_config.fault_source if req.fault_config else None
        ensure_fault_allowed(
            settings=self.settings,
            fault_scenario=req.fault_scenario,
            fault_source=fault_source,
        )
        corr_id = req.correlation_id or f"corr-p16-{uuid.uuid4().hex[:8]}"
        digest_input = {
            "candidate_id": req.candidate_id,
            "prompt_version": req.prompt_version,
            "model_version": req.model_version,
            "artifact_payload": req.artifact_payload,
        }
        payload_sha = compute_payload_sha256(digest_input)
        raw_id = f"{req.idempotency_key}:{uuid.uuid4().hex}".encode()
        exec_id = f"exec-{hashlib.sha256(raw_id).hexdigest()[:10]}"
        initial = ExecutionRecord(
            execution_id=exec_id,
            candidate_id=req.candidate_id,
            prompt_version=req.prompt_version,
            model_version=req.model_version,
            idempotency_key=req.idempotency_key,
            correlation_id=corr_id,
            payload_sha256=payload_sha,
            state="SUBMITTED",
            max_retries=self.settings.max_task_retries,
            reason_code="EXECUTION_SUBMITTED",
            step_transitions=["ApiGateway:Ingress", "Lambda:IdempotencyGuard"],
        )
        try:
            self.adapter.reserve_idempotency(record=initial)
        except DuplicateIdempotencyError as exc:
            if exc.conflict:
                self.adapter.emit_log(
                    execution_id=exc.existing.execution_id,
                    correlation_id=corr_id,
                    idempotency_key=req.idempotency_key,
                    step="Lambda:IdempotencyGuard",
                    state=exc.existing.state,
                    reason_code="IDEMPOTENCY_CONFLICT",
                )
                raise IdempotencyConflictError(
                    f"IDEMPOTENCY_CONFLICT: key '{req.idempotency_key}' conflicts with active run"
                ) from exc
            replay = exc.existing.model_copy(update={"idempotent_replay": True})
            self.adapter.emit_log(
                execution_id=replay.execution_id,
                correlation_id=corr_id,
                idempotency_key=req.idempotency_key,
                step="Lambda:IdempotencyGuard",
                state=replay.state,
                reason_code="DUPLICATE_REPLAY_PREVENTED",
                details={"side_effect_count": replay.side_effect_count},
            )
            return replay

        self._last_requests[exec_id] = req
        return self._run_from_step(initial, req, resumed=False)

    def resume(self, execution_id: str, req: ResumeExecutionRequest) -> ExecutionRecord:
        """Resume an interrupted or storage-failed run from its DynamoDB checkpoint."""
        record = self.adapter.get_execution(execution_id)
        if record is None:
            raise ExecutionNotFoundError(f"Unknown execution_id: {execution_id}")
        if req.caller_role == "unauthorized-caller":
            return self._catch_access_denied(record, "caller lacks resume permission")
        recoverable = record.state == "INTERRUPTED" or (
            record.state == "FAILED"
            and record.reason_code == "ARTIFACT_STORAGE_FAILURE"
            and bool(record.checkpoint.get("task_completed"))
        )
        if not recoverable:
            raise NonRecoverableStateError(
                f"Execution '{execution_id}' ({record.state}/{record.reason_code}) non-recoverable"
            )
        prior_req = self._last_requests[execution_id]
        if req.clear_faults:
            self.adapter.clear_faults()
            prior_req = prior_req.model_copy(
                update={"fault_scenario": "none", "fault_config": None}
            )
        self.adapter.emit_log(
            execution_id=execution_id,
            correlation_id=record.correlation_id,
            idempotency_key=record.idempotency_key,
            step="Lambda:CheckpointResume",
            state=record.state,
            reason_code="EXECUTION_RESUMED",
            details={"reason": req.reason},
        )
        return self._run_from_step(record, prior_req, resumed=True)

    def get_execution(self, execution_id: str) -> ExecutionRecord:
        record = self.adapter.get_execution(execution_id)
        if record is None:
            raise ExecutionNotFoundError(f"Unknown execution_id: {execution_id}")
        return record

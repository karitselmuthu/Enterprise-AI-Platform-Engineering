"""Bounded state machine orchestrator with retries, timeouts, pause, and resume."""

import json
import time
from typing import Any

from application.models import (
    TERMINAL_STATUSES,
    WORKFLOW_STEPS,
    ExecutionDetail,
    ResumeExecutionRequest,
    StartExecutionRequest,
)
from config.settings import WorkflowSettings
from platform_shared.logging import get_logger

from handlers.state_store import ExecutionStore, StoredExecution
from handlers.task_handlers import (
    MalformedOutputError,
    PermanentTaskError,
    StepTimeoutError,
    TaskHandlerRegistry,
    TransientTaskError,
    redact_sensitive_fields,
)


class OrchestratorError(Exception):
    """Base error mapped cleanly to HTTP error responses."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


class ExecutionNotFoundError(OrchestratorError):
    """Raised when an execution_id is missing from the store."""

    def __init__(self, execution_id: str) -> None:
        super().__init__(404, "EXECUTION_NOT_FOUND", f"Execution '{execution_id}' not found")


class InvalidTransitionError(OrchestratorError):
    """Raised on invalid state transition (e.g., resuming a SUCCEEDED workflow)."""

    def __init__(self, message: str) -> None:
        super().__init__(409, "INVALID_TRANSITION", message)


class OrchestratorUnavailableError(OrchestratorError):
    """Raised when checkpoint store or capacity prevents accepting work."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(503, error_code, message)


class WorkflowOrchestrator:
    """Coordinates 5-step execution with ASL-aligned retry, timeout, and checkpointing."""

    def __init__(
        self,
        settings: WorkflowSettings,
        store: ExecutionStore,
        handlers: TaskHandlerRegistry,
    ) -> None:
        self._settings = settings
        self._store = store
        self._handlers = handlers
        self._logger = get_logger("03-workflow-orchestration")

    def start_execution(self, req: StartExecutionRequest) -> ExecutionDetail:
        """Start a workflow or return the deduplicated record for idempotency_key."""
        existing = self._store.find_by_idempotency_key(req.idempotency_key)
        if existing is not None:
            self._log_event(
                "workflow_deduplicated",
                execution_id=existing.execution_id,
                idempotency_key=req.idempotency_key,
            )
            return existing

        try:
            stored = self._store.create(req)
        except OverflowError as exc:
            raise OrchestratorUnavailableError("CAPACITY_EXCEEDED", str(exc)) from exc
        except RuntimeError as exc:
            raise OrchestratorUnavailableError("STATE_STORE_UNAVAILABLE", str(exc)) from exc
        except ValueError as exc:
            raise InvalidTransitionError(str(exc)) from exc

        safe_payload = redact_sensitive_fields(req.payload, self._settings.redact_keys)
        self._log_event(
            "workflow_started",
            execution_id=stored.detail.execution_id,
            tenant_id=req.tenant_id,
            category=req.category,
            payload=safe_payload,
        )
        return self._advance_from_checkpoint(stored)

    def resume_execution(
        self,
        execution_id: str,
        resume_req: ResumeExecutionRequest | None = None,
    ) -> ExecutionDetail:
        """Resume a PAUSED or INTERRUPTED execution strictly from its checkpoint."""
        stored = self._store.get_internal(execution_id)
        if stored is None:
            raise ExecutionNotFoundError(execution_id)

        if stored.detail.status in TERMINAL_STATUSES:
            raise InvalidTransitionError(
                f"Cannot resume execution in terminal status '{stored.detail.status}'"
            )
        if stored.detail.status not in {"PAUSED", "INTERRUPTED"}:
            raise InvalidTransitionError(
                f"Execution must be PAUSED or INTERRUPTED to resume (got '{stored.detail.status}')"
            )

        opts = resume_req or ResumeExecutionRequest()
        if opts.clear_pause:
            stored.pause_after_step = None
        if opts.override_transient_failures is not None:
            stored.remaining_transient_failures = opts.override_transient_failures
        if opts.override_step_delay_seconds is not None:
            stored.step_delay_seconds = opts.override_step_delay_seconds

        next_idx = stored.detail.next_step_index
        next_step = WORKFLOW_STEPS[next_idx] if next_idx < len(WORKFLOW_STEPS) else "complete"
        self._store.record_transition(
            execution_id,
            step=next_step,
            event_type="EXECUTION_RESUMED",
            status="RUNNING",
            current_step=next_step,
            detail=f"Resumed cleanly from checkpoint index {next_idx}",
        )
        self._log_event(
            "workflow_resumed",
            execution_id=execution_id,
            checkpoint_index=next_idx,
            next_step=next_step,
        )
        return self._advance_from_checkpoint(stored)

    def interrupt_execution(
        self, execution_id: str, reason: str = "MANUAL_INTERRUPT"
    ) -> ExecutionDetail:
        """Interrupt a non-terminal execution while preserving its checkpoint."""
        stored = self._store.get_internal(execution_id)
        if stored is None:
            raise ExecutionNotFoundError(execution_id)
        if stored.detail.status in TERMINAL_STATUSES:
            raise InvalidTransitionError(
                f"Cannot interrupt terminal execution '{stored.detail.status}'"
            )
        idx = stored.detail.next_step_index
        step_name = WORKFLOW_STEPS[idx] if idx < len(WORKFLOW_STEPS) else "complete"
        detail = self._store.record_transition(
            execution_id,
            step=step_name,
            event_type="EXECUTION_INTERRUPTED",
            status="INTERRUPTED",
            current_step=step_name,
            detail=f"Interrupted ({reason}) at checkpoint index {idx}",
        )
        self._log_event(
            "workflow_interrupted",
            execution_id=execution_id,
            reason=reason,
            checkpoint_index=idx,
        )
        return detail

    def cancel_execution(
        self, execution_id: str, reason: str = "OPERATOR_CANCEL"
    ) -> ExecutionDetail:
        """Cancel a non-terminal execution."""
        stored = self._store.get_internal(execution_id)
        if stored is None:
            raise ExecutionNotFoundError(execution_id)
        if stored.detail.status in TERMINAL_STATUSES:
            raise InvalidTransitionError(
                f"Execution '{execution_id}' already terminal ('{stored.detail.status}')"
            )
        idx = stored.detail.next_step_index
        step_name = WORKFLOW_STEPS[idx] if idx < len(WORKFLOW_STEPS) else "complete"
        detail = self._store.record_transition(
            execution_id,
            step=step_name,
            event_type="EXECUTION_CANCELLED",
            status="CANCELLED",
            current_step=None,
            error_code="WORKFLOW_CANCELLED",
            error_message=reason,
            detail=f"Cancelled at checkpoint index {idx}",
        )
        self._log_event("workflow_cancelled", execution_id=execution_id, reason=reason)
        return detail

    def get_execution(self, execution_id: str) -> ExecutionDetail:
        detail = self._store.get(execution_id)
        if detail is None:
            raise ExecutionNotFoundError(execution_id)
        return detail

    def _advance_from_checkpoint(self, stored: StoredExecution) -> ExecutionDetail:
        exec_id = stored.detail.execution_id
        start_idx = stored.detail.next_step_index

        for idx in range(start_idx, len(WORKFLOW_STEPS)):
            step = WORKFLOW_STEPS[idx]
            outcome = self._run_step_with_policy(stored, step)
            if outcome is not None:
                return outcome

            if stored.pause_after_step == step and idx + 1 < len(WORKFLOW_STEPS):
                paused = self._store.record_transition(
                    exec_id,
                    step=step,
                    event_type="EXECUTION_PAUSED",
                    status="PAUSED",
                    current_step=WORKFLOW_STEPS[idx + 1],
                    detail=f"Paused cleanly after step '{step}'",
                )
                self._log_event("workflow_paused", execution_id=exec_id, paused_after=step)
                return paused

        done = self._store.record_transition(
            exec_id,
            step="complete",
            event_type="WORKFLOW_SUCCEEDED",
            status="SUCCEEDED",
            current_step=None,
            detail="All workflow steps completed",
        )
        self._log_event("workflow_succeeded", execution_id=exec_id)
        return done

    def _run_step_with_policy(
        self, stored: StoredExecution, step: str
    ) -> ExecutionDetail | None:
        exec_id = stored.detail.execution_id
        max_attempts = 1 + (self._settings.max_retries if step == "process" else 0)

        for attempt in range(1, max_attempts + 1):
            self._store.record_transition(
                exec_id,
                step=step,
                event_type="STEP_STARTED",
                status="RUNNING",
                attempt=attempt,
                current_step=step,
                detail=f"Starting '{step}' attempt {attempt}",
            )
            try:
                output = self._handlers.execute_step(
                    step,
                    stored,
                    step_timeout_seconds=self._settings.step_timeout_seconds,
                )
                self._store.record_transition(
                    exec_id,
                    step=step,
                    event_type="STEP_SUCCEEDED",
                    status="RUNNING",
                    attempt=attempt,
                    current_step=step,
                    checkpoint_output=output,
                    advance_checkpoint=True,
                    failover_used=bool(output.get("failover_used", False)),
                    detail=f"Completed step '{step}' on attempt {attempt}",
                )
                return None
            except StepTimeoutError as exc:
                self._log_event("step_timed_out", execution_id=exec_id, step=step, error=str(exc))
                return self._store.record_transition(
                    exec_id,
                    step=step,
                    event_type="STEP_TIMED_OUT",
                    status="TIMED_OUT",
                    attempt=attempt,
                    current_step=step,
                    error_code="STEP_TIMEOUT",
                    error_message=str(exc),
                    detail=str(exc),
                )
            except (PermanentTaskError, MalformedOutputError) as exc:
                code = (
                    "MALFORMED_OUTPUT"
                    if isinstance(exc, MalformedOutputError)
                    else "PERMANENT_TASK_ERROR"
                )
                self._log_event(
                    "step_failed_permanent",
                    execution_id=exec_id,
                    step=step,
                    error_code=code,
                )
                return self._store.record_transition(
                    exec_id,
                    step=step,
                    event_type="STEP_FAILED",
                    status="FAILED",
                    attempt=attempt,
                    current_step=step,
                    error_code=code,
                    error_message=str(exc),
                    detail=str(exc),
                )
            except TransientTaskError as exc:
                if attempt < max_attempts:
                    delay = self._settings.retry_delay_seconds * (
                        self._settings.retry_backoff_rate ** (attempt - 1)
                    )
                    self._store.record_transition(
                        exec_id,
                        step=step,
                        event_type="STEP_RETRY_SCHEDULED",
                        status="RUNNING",
                        attempt=attempt,
                        current_step=step,
                        retry_increment_step=step,
                        detail=f"Transient failure ({exc}); retrying in {delay:.3f}s",
                    )
                    if delay > 0:
                        time.sleep(delay)
                    continue

                self._log_event(
                    "step_retries_exhausted",
                    execution_id=exec_id,
                    step=step,
                    attempts=attempt,
                )
                return self._store.record_transition(
                    exec_id,
                    step=step,
                    event_type="STEP_FAILED",
                    status="FAILED",
                    attempt=attempt,
                    current_step=step,
                    error_code="RETRIES_EXHAUSTED",
                    error_message=str(exc),
                    detail=f"Transient failure persisted after {attempt} attempt(s)",
                )
        return None

    def _log_event(self, event: str, **fields: Any) -> None:
        record = {"event": event, **fields}
        self._logger.info(json.dumps(record, default=str))

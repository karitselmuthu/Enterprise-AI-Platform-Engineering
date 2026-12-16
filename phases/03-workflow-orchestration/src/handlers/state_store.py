"""Thread-safe checkpoint, idempotency, and transition history store."""

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Lock
from typing import Any

from application.models import (
    ExecutionDetail,
    ExecutionSummary,
    OrchestratorMetrics,
    StartExecutionRequest,
    StateTransitionEvent,
    WorkflowStatus,
)


@dataclass
class StoredExecution:
    """Internal mutable workflow execution record guarded by store lock."""

    detail: ExecutionDetail
    request: StartExecutionRequest
    remaining_transient_failures: int = 0
    step_delay_seconds: float = 0.0
    pause_after_step: str | None = None
    permanent_error: bool = False
    malformed_output: bool = False
    primary_unavailable: bool = False
    events: list[StateTransitionEvent] = field(default_factory=list)


class ExecutionStore:
    """In-memory checkpointed execution store and idempotency registry."""

    def __init__(self, max_active_executions: int = 50) -> None:
        self._lock = Lock()
        self._max_active_executions = max_active_executions
        self._records: dict[str, StoredExecution] = {}
        self._idempotency_map: dict[str, str] = {}
        self._available = True

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def find_by_idempotency_key(self, key: str | None) -> ExecutionDetail | None:
        if not key:
            return None
        with self._lock:
            exec_id = self._idempotency_map.get(key)
            if not exec_id or exec_id not in self._records:
                return None
            snap = deepcopy(self._records[exec_id].detail)
            snap.deduplicated = True
            return snap

    def create(self, req: StartExecutionRequest) -> StoredExecution:
        with self._lock:
            if not self._available:
                raise RuntimeError("ExecutionStore is unavailable")
            active = sum(
                1
                for item in self._records.values()
                if item.detail.status in {"PENDING", "RUNNING", "PAUSED", "INTERRUPTED"}
            )
            if active >= self._max_active_executions:
                raise OverflowError("Max active executions capacity reached")
            if req.execution_id in self._records:
                raise ValueError(f"Duplicate execution_id: {req.execution_id}")

            now = datetime.now(UTC)
            detail = ExecutionDetail(
                execution_id=req.execution_id,
                status="PENDING",
                tenant_id=req.tenant_id,
                actor_id=req.actor_id,
                category=req.category,
                idempotency_key=req.idempotency_key,
                created_at=now,
                updated_at=now,
            )
            stored = StoredExecution(
                detail=detail,
                request=req,
                remaining_transient_failures=req.simulate_transient_failures,
                step_delay_seconds=req.simulate_step_delay_seconds,
                pause_after_step=req.pause_after_step,
                permanent_error=req.simulate_permanent_error,
                malformed_output=req.simulate_malformed_output,
                primary_unavailable=req.simulate_primary_unavailable,
            )
            self._records[req.execution_id] = stored
            if req.idempotency_key:
                self._idempotency_map[req.idempotency_key] = req.execution_id
            self._append_event_locked(
                stored,
                step="workflow",
                event_type="EXECUTION_CREATED",
                status="PENDING",
                attempt=1,
                detail="Workflow accepted at initial state",
            )
            return stored

    def get(self, execution_id: str) -> ExecutionDetail | None:
        with self._lock:
            stored = self._records.get(execution_id)
            if stored is None:
                return None
            return deepcopy(stored.detail)

    def get_internal(self, execution_id: str) -> StoredExecution | None:
        with self._lock:
            return self._records.get(execution_id)

    def list_summaries(self) -> list[ExecutionSummary]:
        with self._lock:
            return [
                ExecutionSummary(
                    execution_id=item.detail.execution_id,
                    status=item.detail.status,
                    tenant_id=item.detail.tenant_id,
                    category=item.detail.category,
                    next_step_index=item.detail.next_step_index,
                    completed_steps=list(item.detail.completed_steps),
                    updated_at=item.detail.updated_at,
                )
                for item in self._records.values()
            ]

    def record_transition(
        self,
        execution_id: str,
        *,
        step: str,
        event_type: str,
        status: WorkflowStatus,
        attempt: int = 1,
        detail: str = "",
        current_step: str | None = None,
        checkpoint_output: dict[str, Any] | None = None,
        advance_checkpoint: bool = False,
        error_code: str | None = None,
        error_message: str | None = None,
        retry_increment_step: str | None = None,
        failover_used: bool = False,
    ) -> ExecutionDetail:
        with self._lock:
            stored = self._records[execution_id]
            d = stored.detail
            d.status = status
            d.current_step = current_step
            d.updated_at = datetime.now(UTC)
            if error_code is not None:
                d.error_code = error_code
                d.error_message = error_message
            if retry_increment_step is not None:
                d.retry_counts[retry_increment_step] = (
                    d.retry_counts.get(retry_increment_step, 0) + 1
                )
            if failover_used:
                d.failover_used = True
            if checkpoint_output is not None and advance_checkpoint:
                if step not in d.completed_steps:
                    d.completed_steps.append(step)
                d.step_outputs[step] = checkpoint_output
                d.next_step_index = len(d.completed_steps)
            self._append_event_locked(
                stored,
                step=step,
                event_type=event_type,
                status=status,
                attempt=attempt,
                detail=detail,
            )
            return deepcopy(d)

    def metrics_snapshot(self) -> OrchestratorMetrics:
        with self._lock:
            counts: dict[str, int] = {}
            retries = 0
            failovers = 0
            for item in self._records.values():
                st = item.detail.status
                counts[st] = counts.get(st, 0) + 1
                retries += sum(item.detail.retry_counts.values())
                if item.detail.failover_used:
                    failovers += 1
            return OrchestratorMetrics(
                total_executions=len(self._records),
                status_counts=counts,
                total_retries=retries,
                failover_executions=failovers,
            )

    @staticmethod
    def _append_event_locked(
        stored: StoredExecution,
        *,
        step: str,
        event_type: str,
        status: WorkflowStatus,
        attempt: int,
        detail: str,
    ) -> None:
        event = StateTransitionEvent(
            sequence=len(stored.detail.history) + 1,
            step=step,
            event_type=event_type,
            status=status,
            attempt=attempt,
            detail=detail,
        )
        stored.detail.history.append(event)

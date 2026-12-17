"""Consumer idempotency ledger ensuring at-most-once business side effects."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from typing import Any

from application.models import EventEnvelope


@dataclass(frozen=True)
class BusinessOutcome:
    """Recorded business execution linked to a unique (tenant_id, idempotency_key)."""

    tenant_id: str
    idempotency_key: str
    message_id: str
    worker_used: str
    applied_at: datetime
    result: dict[str, Any]


def redact_sensitive_fields(data: Any, redact_keys: tuple[str, ...]) -> Any:
    """Recursively mask sensitive fields before emitting JSON logs."""
    if isinstance(data, dict):
        return {
            key: (
                "[REDACTED]"
                if str(key).lower() in redact_keys
                else redact_sensitive_fields(val, redact_keys)
            )
            for key, val in data.items()
        }
    if isinstance(data, list):
        return [redact_sensitive_fields(item, redact_keys) for item in data]
    return data


class IdempotencyLedger:
    """Tracks applied idempotency keys so duplicate deliveries produce zero extra side effects."""

    def __init__(
        self,
        side_effect_callback: Callable[[EventEnvelope], dict[str, Any]] | None = None,
    ) -> None:
        self._lock = Lock()
        self._applied: dict[tuple[str, str], BusinessOutcome] = {}
        self._side_effect_callback = side_effect_callback
        self._duplicates_prevented = 0

    def is_applied(self, tenant_id: str, idempotency_key: str) -> bool:
        with self._lock:
            return (tenant_id, idempotency_key) in self._applied

    def execute_idempotent(
        self,
        envelope: EventEnvelope,
        *,
        worker_used: str,
    ) -> tuple[BusinessOutcome, bool]:
        """Apply business side effect at most once; return (outcome, duplicate_skipped)."""
        composite = (envelope.tenant_id, envelope.idempotency_key)
        with self._lock:
            existing = self._applied.get(composite)
            if existing is not None:
                self._duplicates_prevented += 1
                return existing, True

            result = (
                self._side_effect_callback(envelope)
                if self._side_effect_callback is not None
                else {"event_type": envelope.event_type, "applied": True}
            )
            outcome = BusinessOutcome(
                tenant_id=envelope.tenant_id,
                idempotency_key=envelope.idempotency_key,
                message_id=envelope.message_id,
                worker_used=worker_used,
                applied_at=datetime.now(UTC),
                result=result,
            )
            self._applied[composite] = outcome
            return outcome, False

    def outcome_count(self) -> int:
        with self._lock:
            return len(self._applied)

    def duplicates_prevented(self) -> int:
        with self._lock:
            return self._duplicates_prevented

    def outcomes(self) -> list[BusinessOutcome]:
        with self._lock:
            return list(self._applied.values())

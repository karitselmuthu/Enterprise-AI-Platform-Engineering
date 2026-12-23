"""Idempotent message consumer handling retries, crashes, poison DLQ, and failover."""

import json

from config.settings import MessagingSettings
from handlers.idempotency import (
    IdempotencyInProgressError,
    IdempotencyLedger,
    IdempotencyStoreUnavailableError,
)
from handlers.queue_broker import BrokerUnavailableError, QueueBroker, QueuedMessage
from platform_shared.logging import get_logger

from application.models import (
    ConsumeBatchResult,
    ConsumeItemResult,
    ConsumeRequest,
    ReplayDlqRequest,
    ReplayResult,
)


class EventConsumer:
    """Consumes queue deliveries safely with idempotency, bounded retries, and DLQ quarantine."""

    def __init__(
        self,
        settings: MessagingSettings,
        broker: QueueBroker,
        ledger: IdempotencyLedger,
    ) -> None:
        self._settings = settings
        self._broker = broker
        self._ledger = ledger
        self._logger = get_logger("05-messaging-events")
        self._primary_worker_healthy = True
        self._standby_worker_healthy = True

    def set_primary_worker_healthy(self, healthy: bool) -> None:
        self._primary_worker_healthy = healthy

    def set_standby_worker_healthy(self, healthy: bool) -> None:
        self._standby_worker_healthy = healthy

    def _select_worker(self) -> tuple[str, bool]:
        if self._primary_worker_healthy:
            return "primary-consumer", False
        if self._settings.failover_enabled and self._standby_worker_healthy:
            return "standby-consumer", True
        raise BrokerUnavailableError("Both primary and standby consumer workers unavailable")

    def consume_batch(self, req: ConsumeRequest | None = None) -> ConsumeBatchResult:
        opts = req or ConsumeRequest()
        items = self._broker.receive_messages(max_messages=opts.max_messages)
        outcomes: list[ConsumeItemResult] = []

        for item in items:
            outcomes.append(self._process_one(item))

        return ConsumeBatchResult(
            received=len(items),
            outcomes=outcomes,
            total_business_outcomes=self._ledger.outcome_count(),
        )

    def _process_one(self, item: QueuedMessage) -> ConsumeItemResult:
        env = item.envelope
        handle = item.receipt_handle or ""

        if item.is_poison:
            moved = self._broker.nack(handle, reason="POISON_MESSAGE", force_dlq=True)
            self._log_event(
                "message_quarantined", message_id=env.message_id, reason="POISON_MESSAGE"
            )
            return ConsumeItemResult(
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                receive_count=item.receive_count,
                outcome="MOVED_TO_DLQ" if moved else "RETRY_REQUEUED",
                detail="Poison message quarantined directly to DLQ",
            )

        if item.remaining_transient_failures > 0:
            item.remaining_transient_failures -= 1
            moved = self._broker.nack(handle, reason="TRANSIENT_FAILURE")
            event_name = "message_moved_to_dlq" if moved else "message_retry_scheduled"
            self._log_event(event_name, message_id=env.message_id, receive_count=item.receive_count)
            return ConsumeItemResult(
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                receive_count=item.receive_count,
                outcome="MOVED_TO_DLQ" if moved else "RETRY_REQUEUED",
                detail="Transient downstream error during consumption",
            )

        try:
            worker_used, failover_used = self._select_worker()
        except BrokerUnavailableError as exc:
            moved = self._broker.nack(handle, reason="WORKER_UNAVAILABLE")
            return ConsumeItemResult(
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                receive_count=item.receive_count,
                outcome="MOVED_TO_DLQ" if moved else "RETRY_REQUEUED",
                detail=exc.message,
            )

        try:
            _outcome, duplicate_skipped = self._ledger.execute_idempotent(
                env, worker_used=worker_used
            )
        except IdempotencyInProgressError as exc:
            delay_s = exc.remaining_seconds()
            moved = self._broker.nack(
                handle,
                reason="IDEMPOTENCY_IN_PROGRESS",
                retry_delay_seconds=delay_s,
                allow_dlq=False,
            )
            self._log_event(
                "message_lease_conflict",
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                retry_delay_seconds=round(delay_s, 3),
            )
            return ConsumeItemResult(
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                receive_count=item.receive_count,
                outcome="MOVED_TO_DLQ" if moved else "RETRY_REQUEUED",
                worker_used=worker_used,
                failover_used=failover_used,
                detail=str(exc),
            )
        except IdempotencyStoreUnavailableError as exc:
            # Side effect may already have executed; defer safely instead of re-marking FAILED
            moved = self._broker.nack(
                handle,
                reason="LEDGER_PERSISTENCE_RETRY",
                retry_delay_seconds=1.0,
                allow_dlq=False,
            )
            self._log_event(
                "idempotency_persistence_retry",
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                error=str(exc),
            )
            return ConsumeItemResult(
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                receive_count=item.receive_count,
                outcome="MOVED_TO_DLQ" if moved else "RETRY_REQUEUED",
                worker_used=worker_used,
                failover_used=failover_used,
                detail=f"Idempotency ledger write deferred: {exc}",
            )
        except Exception as exc:
            moved = self._broker.nack(handle, reason="SIDE_EFFECT_FAILED")
            self._log_event(
                "message_execution_failed",
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                error=str(exc),
            )
            return ConsumeItemResult(
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                receive_count=item.receive_count,
                outcome="MOVED_TO_DLQ" if moved else "RETRY_REQUEUED",
                worker_used=worker_used,
                failover_used=failover_used,
                detail=f"Retryable side-effect failure: {exc}",
            )

        # Simulate consumer crash AFTER business side effect / state write BEFORE ACK
        if item.crash_before_ack and not duplicate_skipped:
            item.crash_before_ack = False
            self._log_event(
                "consumer_crashed_before_ack",
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
            )
            return ConsumeItemResult(
                message_id=env.message_id,
                idempotency_key=env.idempotency_key,
                receive_count=item.receive_count,
                outcome="CRASHED_BEFORE_ACK",
                worker_used=worker_used,
                failover_used=failover_used,
                detail="Simulated crash after side effect before DeleteMessage ACK",
            )

        self._broker.acknowledge(handle)
        result_code = "DUPLICATE_SKIPPED" if duplicate_skipped else "PROCESSED"
        self._log_event(
            "message_consumed",
            message_id=env.message_id,
            idempotency_key=env.idempotency_key,
            outcome=result_code,
            worker=worker_used,
        )
        return ConsumeItemResult(
            message_id=env.message_id,
            idempotency_key=env.idempotency_key,
            receive_count=item.receive_count,
            outcome=result_code,
            worker_used=worker_used,
            failover_used=failover_used,
            detail="Duplicate skipped safely" if duplicate_skipped else "Processed & acknowledged",
        )

    def replay_dlq(self, req: ReplayDlqRequest | None = None) -> ReplayResult:
        opts = req or ReplayDlqRequest()
        ids = self._broker.replay_dlq(
            max_messages=opts.max_messages, clear_faults=opts.clear_faults
        )
        self._log_event("dlq_replayed", count=len(ids))
        return ReplayResult(replayed_count=len(ids), replayed_message_ids=ids)

    def _log_event(self, event: str, **fields: object) -> None:
        self._logger.info(json.dumps({"event": event, **fields}, default=str))

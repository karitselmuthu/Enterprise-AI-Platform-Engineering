"""SQS-compatible queue broker with visibility leases, DLQ redrive, and boto3 adapter."""

import json
import time
from dataclasses import dataclass, field
from threading import Lock
from typing import Any
from uuid import uuid4

import boto3
from application.models import EventEnvelope
from config.settings import MessagingSettings


class BrokerError(Exception):
    """Base error mapped cleanly to HTTP error responses."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


class BrokerUnavailableError(BrokerError):
    """Raised when the message broker dependency is marked unavailable."""

    def __init__(self, message: str = "Message broker is unavailable") -> None:
        super().__init__(503, "BROKER_UNAVAILABLE", message)


class QueueCapacityError(BrokerError):
    """Raised when active queue depth reaches max_queue_depth."""

    def __init__(self, depth: int) -> None:
        super().__init__(503, "QUEUE_CAPACITY_EXCEEDED", f"Queue reached capacity ({depth})")


@dataclass
class QueuedMessage:
    """Internal broker envelope tracking visibility, retries, and fault knobs."""

    envelope: EventEnvelope
    available_at: float
    remaining_transient_failures: int = 0
    is_poison: bool = False
    crash_before_ack: bool = False
    receive_count: int = 0
    receipt_handle: str | None = None
    visibility_deadline: float | None = None
    dlq_reason: str | None = None
    history: list[str] = field(default_factory=list)


class InMemorySQSBroker:
    """Thread-safe SQS Standard queue simulator with visibility timeout and redrive DLQ."""

    def __init__(self, settings: MessagingSettings) -> None:
        self._lock = Lock()
        self._settings = settings
        self._ready: list[QueuedMessage] = []
        self._inflight: dict[str, QueuedMessage] = {}
        self._dlq: list[QueuedMessage] = []
        self._available = True

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def enqueue(
        self,
        envelope: EventEnvelope,
        *,
        delay_seconds: float = 0.0,
        transient_failures: int = 0,
        is_poison: bool = False,
        crash_before_ack: bool = False,
    ) -> QueuedMessage:
        with self._lock:
            if not self._available:
                raise BrokerUnavailableError()
            total_active = len(self._ready) + len(self._inflight)
            if total_active >= self._settings.max_queue_depth:
                raise QueueCapacityError(total_active)
            msg = QueuedMessage(
                envelope=envelope,
                available_at=time.monotonic() + max(0.0, delay_seconds),
                remaining_transient_failures=transient_failures,
                is_poison=is_poison,
                crash_before_ack=crash_before_ack,
            )
            msg.history.append("ENQUEUED")
            self._ready.append(msg)
            return msg

    def expire_visibility(self, *, force: bool = False) -> int:
        """Return expired in-flight messages to ready queue or redrive to DLQ."""
        with self._lock:
            now = time.monotonic()
            return self._expire_visibility_locked(now, force=force)

    def _expire_visibility_locked(self, now: float, *, force: bool = False) -> int:
        expired_handles = [
            handle
            for handle, item in self._inflight.items()
            if force or (item.visibility_deadline is not None and item.visibility_deadline <= now)
        ]
        moved = 0
        for handle in expired_handles:
            item = self._inflight.pop(handle)
            item.receipt_handle = None
            item.visibility_deadline = None
            if item.receive_count >= self._settings.max_receive_count:
                item.dlq_reason = "VISIBILITY_RETRIES_EXHAUSTED"
                item.history.append("MOVED_TO_DLQ")
                self._dlq.append(item)
            else:
                item.available_at = now
                item.history.append("VISIBILITY_EXPIRED")
                self._ready.append(item)
            moved += 1
        return moved

    def receive_messages(self, max_messages: int = 10) -> list[QueuedMessage]:
        with self._lock:
            if not self._available:
                raise BrokerUnavailableError()
            now = time.monotonic()
            self._expire_visibility_locked(now, force=False)

            delivered: list[QueuedMessage] = []
            still_delayed: list[QueuedMessage] = []
            for item in self._ready:
                if len(delivered) < max_messages and item.available_at <= now:
                    item.receive_count += 1
                    handle = f"rh-{uuid4().hex[:12]}"
                    item.receipt_handle = handle
                    item.visibility_deadline = now + self._settings.visibility_timeout_seconds
                    item.history.append(f"RECEIVED#{item.receive_count}")
                    self._inflight[handle] = item
                    delivered.append(item)
                else:
                    still_delayed.append(item)
            self._ready = still_delayed
            return delivered

    def acknowledge(self, receipt_handle: str) -> None:
        with self._lock:
            if not self._available:
                raise BrokerUnavailableError()
            item = self._inflight.pop(receipt_handle, None)
            if item is not None:
                item.receipt_handle = None
                item.visibility_deadline = None
                item.history.append("ACKNOWLEDGED")

    def nack(self, receipt_handle: str, reason: str, force_dlq: bool = False) -> bool:
        """Release lease cleanly; moves to DLQ if force_dlq or max_receive_count reached."""
        with self._lock:
            item = self._inflight.pop(receipt_handle, None)
            if item is None:
                return False
            item.receipt_handle = None
            item.visibility_deadline = None
            if force_dlq or item.receive_count >= self._settings.max_receive_count:
                item.dlq_reason = reason
                item.history.append(f"MOVED_TO_DLQ:{reason}")
                self._dlq.append(item)
                return True
            item.available_at = time.monotonic()
            item.history.append(f"NACK_RETRY:{reason}")
            self._ready.append(item)
            return False

    def replay_dlq(self, max_messages: int = 10, clear_faults: bool = True) -> list[str]:
        with self._lock:
            if not self._available:
                raise BrokerUnavailableError()
            replayed_ids: list[str] = []
            remaining: list[QueuedMessage] = []
            for item in self._dlq:
                if len(replayed_ids) < max_messages:
                    item.receive_count = 0
                    item.dlq_reason = None
                    if clear_faults:
                        item.is_poison = False
                        item.remaining_transient_failures = 0
                        item.crash_before_ack = False
                    item.available_at = time.monotonic()
                    item.history.append("REPLAYED_FROM_DLQ")
                    self._ready.append(item)
                    replayed_ids.append(item.envelope.message_id)
                else:
                    remaining.append(item)
            self._dlq = remaining
            return replayed_ids

    def snapshot_depths(self) -> tuple[int, int, int]:
        with self._lock:
            return len(self._ready), len(self._inflight), len(self._dlq)

    def list_dlq(self) -> list[dict[str, Any]]:
        with self._lock:
            return [
                {
                    "message_id": item.envelope.message_id,
                    "idempotency_key": item.envelope.idempotency_key,
                    "tenant_id": item.envelope.tenant_id,
                    "receive_count": item.receive_count,
                    "dlq_reason": item.dlq_reason,
                    "history": list(item.history),
                }
                for item in self._dlq
            ]


class SQSAdapter:
    """Thin boto3 SQS client bridge for LocalStack and AWS Sandbox deployment."""

    def __init__(self, settings: MessagingSettings, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client

    def _sqs(self) -> Any:
        if self._client is not None:
            return self._client
        kwargs: dict[str, Any] = {"region_name": self._settings.aws_region}
        if self._settings.environment in {"local", "localstack"}:
            kwargs["endpoint_url"] = self._settings.localstack_endpoint
        self._client = boto3.client("sqs", **kwargs)
        return self._client

    def send_event(self, envelope: EventEnvelope) -> dict[str, Any]:
        if not self._settings.queue_url:
            raise ValueError("MSG_QUEUE_URL must be configured to invoke SQS")
        res: dict[str, Any] = self._sqs().send_message(
            QueueUrl=self._settings.queue_url,
            MessageBody=envelope.model_dump_json(),
            MessageAttributes={
                "idempotency_key": {
                    "DataType": "String",
                    "StringValue": envelope.idempotency_key,
                }
            },
        )
        return res

    def receive_events(self, max_number: int = 5) -> list[dict[str, Any]]:
        if not self._settings.queue_url:
            raise ValueError("MSG_QUEUE_URL must be configured to receive from SQS")
        resp = self._sqs().receive_message(
            QueueUrl=self._settings.queue_url,
            MaxNumberOfMessages=max_number,
            AttributeNames=["ApproximateReceiveCount"],
        )
        msgs: list[dict[str, Any]] = resp.get("Messages", [])
        for m in msgs:
            json.loads(m["Body"])
        return msgs

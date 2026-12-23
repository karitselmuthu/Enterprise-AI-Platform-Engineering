"""SQS-compatible queue broker with visibility leases, DLQ redrive, and boto3 adapter."""

import json
import math
import time
from dataclasses import dataclass, field
from threading import Lock
from typing import Any, Protocol
from uuid import uuid4

import boto3
from application.models import EventEnvelope
from botocore.exceptions import BotoCoreError, ClientError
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


class QueueBroker(Protocol):
    """Broker contract satisfied by InMemorySQSBroker and SQSEventBroker."""

    def set_available(self, available: bool) -> None: ...

    def is_available(self) -> bool: ...

    def enqueue(
        self,
        envelope: EventEnvelope,
        *,
        delay_seconds: float = 0.0,
        transient_failures: int = 0,
        is_poison: bool = False,
        crash_before_ack: bool = False,
    ) -> QueuedMessage: ...

    def expire_visibility(self, *, force: bool = False) -> int: ...

    def receive_messages(self, max_messages: int = 10) -> list[QueuedMessage]: ...

    def acknowledge(self, receipt_handle: str) -> None: ...

    def nack(
        self,
        receipt_handle: str,
        reason: str,
        force_dlq: bool = False,
        *,
        retry_delay_seconds: float | None = None,
        allow_dlq: bool = True,
    ) -> bool: ...

    def replay_dlq(self, max_messages: int = 10, clear_faults: bool = True) -> list[str]: ...

    def snapshot_depths(self) -> tuple[int, int, int]: ...

    def list_dlq(self) -> list[dict[str, Any]]: ...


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

    def ack(self, receipt_handle: str) -> None:
        """Alias for acknowledge() matching the QueueBroker contract."""
        self.acknowledge(receipt_handle)

    def nack(
        self,
        receipt_handle: str,
        reason: str,
        force_dlq: bool = False,
        *,
        retry_delay_seconds: float | None = None,
        allow_dlq: bool = True,
    ) -> bool:
        """Release lease cleanly; honors retry delay or moves to DLQ if allowed/exhausted."""
        with self._lock:
            item = self._inflight.pop(receipt_handle, None)
            if item is None:
                return False
            item.receipt_handle = None
            item.visibility_deadline = None
            if force_dlq or (allow_dlq and item.receive_count >= self._settings.max_receive_count):
                item.dlq_reason = reason
                item.history.append(f"MOVED_TO_DLQ:{reason}")
                self._dlq.append(item)
                return True
            delay = max(0.0, float(retry_delay_seconds or 0.0))
            if not allow_dlq and item.receive_count > 0:
                # Active-lease deferral is not a consumer fault; avoid burning receive retries
                item.receive_count -= 1
            item.available_at = time.monotonic() + delay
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


class SQSEventBroker(SQSAdapter):
    """QueueBroker implementation backed by AWS SQS / LocalStack SQS via boto3."""

    def __init__(self, settings: MessagingSettings, client: Any | None = None) -> None:
        super().__init__(settings, client=client)
        self._lock = Lock()
        self._available = True
        self._inflight: dict[str, QueuedMessage] = {}
        self._fault_state: dict[str, dict[str, Any]] = {}

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def _require_queue_url(self) -> str:
        with self._lock:
            if not self._available:
                raise BrokerUnavailableError()
        if not self._settings.queue_url:
            raise BrokerUnavailableError("MSG_QUEUE_URL must be configured for SQS backend")
        return self._settings.queue_url

    @staticmethod
    def _build_attributes(
        envelope: EventEnvelope,
        *,
        transient_failures: int = 0,
        is_poison: bool = False,
        crash_before_ack: bool = False,
        dlq_reason: str | None = None,
    ) -> dict[str, dict[str, str]]:
        attrs: dict[str, dict[str, str]] = {
            "idempotency_key": {"DataType": "String", "StringValue": envelope.idempotency_key},
            "tenant_id": {"DataType": "String", "StringValue": envelope.tenant_id},
        }
        if transient_failures > 0 or is_poison or crash_before_ack:
            attrs["fault_meta"] = {
                "DataType": "String",
                "StringValue": json.dumps(
                    {
                        "remaining_transient_failures": transient_failures,
                        "is_poison": is_poison,
                        "crash_before_ack": crash_before_ack,
                    }
                ),
            }
        if dlq_reason:
            attrs["dlq_reason"] = {"DataType": "String", "StringValue": dlq_reason}
        return attrs

    def enqueue(
        self,
        envelope: EventEnvelope,
        *,
        delay_seconds: float = 0.0,
        transient_failures: int = 0,
        is_poison: bool = False,
        crash_before_ack: bool = False,
    ) -> QueuedMessage:
        queue_url = self._require_queue_url()
        params: dict[str, Any] = {
            "QueueUrl": queue_url,
            "MessageBody": envelope.model_dump_json(),
            "MessageAttributes": self._build_attributes(
                envelope,
                transient_failures=transient_failures,
                is_poison=is_poison,
                crash_before_ack=crash_before_ack,
            ),
        }
        if delay_seconds > 0:
            params["DelaySeconds"] = min(900, int(math.ceil(delay_seconds)))

        try:
            self._sqs().send_message(**params)
        except (ClientError, BotoCoreError) as exc:
            raise BrokerUnavailableError(f"SQS send_message failed: {exc}") from exc

        if transient_failures > 0 or is_poison or crash_before_ack:
            with self._lock:
                self._fault_state[envelope.message_id] = {
                    "remaining_transient_failures": transient_failures,
                    "is_poison": is_poison,
                    "crash_before_ack": crash_before_ack,
                }

        msg = QueuedMessage(
            envelope=envelope,
            available_at=time.monotonic() + max(0.0, delay_seconds),
            remaining_transient_failures=transient_failures,
            is_poison=is_poison,
            crash_before_ack=crash_before_ack,
        )
        msg.history.append("ENQUEUED")
        return msg

    def receive_messages(self, max_messages: int = 10) -> list[QueuedMessage]:
        queue_url = self._require_queue_url()
        batch_size = min(10, max(1, max_messages))
        vis_timeout = max(1, int(math.ceil(self._settings.visibility_timeout_seconds)))
        try:
            resp = self._sqs().receive_message(
                QueueUrl=queue_url,
                MaxNumberOfMessages=batch_size,
                VisibilityTimeout=vis_timeout,
                AttributeNames=["ApproximateReceiveCount"],
                MessageAttributeNames=["All"],
            )
        except (ClientError, BotoCoreError) as exc:
            raise BrokerUnavailableError(f"SQS receive_message failed: {exc}") from exc

        delivered: list[QueuedMessage] = []
        now = time.monotonic()
        for raw_msg in resp.get("Messages", []):
            envelope = EventEnvelope.model_validate_json(raw_msg["Body"])
            handle = str(raw_msg["ReceiptHandle"])
            rc = int(raw_msg.get("Attributes", {}).get("ApproximateReceiveCount", 1))
            msg_attrs = raw_msg.get("MessageAttributes", {})
            fault_meta: dict[str, Any] = {}
            if "fault_meta" in msg_attrs and "StringValue" in msg_attrs["fault_meta"]:
                fault_meta = json.loads(msg_attrs["fault_meta"]["StringValue"])

            with self._lock:
                state = self._fault_state.get(envelope.message_id, fault_meta)
                item = QueuedMessage(
                    envelope=envelope,
                    available_at=now,
                    remaining_transient_failures=int(state.get("remaining_transient_failures", 0)),
                    is_poison=bool(state.get("is_poison", False)),
                    crash_before_ack=bool(state.get("crash_before_ack", False)),
                    receive_count=rc,
                    receipt_handle=handle,
                    visibility_deadline=now + vis_timeout,
                )
                item.history.append(f"RECEIVED#{rc}")
                self._inflight[handle] = item
                delivered.append(item)
        return delivered

    def acknowledge(self, receipt_handle: str) -> None:
        queue_url = self._require_queue_url()
        try:
            self._sqs().delete_message(QueueUrl=queue_url, ReceiptHandle=receipt_handle)
        except (ClientError, BotoCoreError) as exc:
            raise BrokerUnavailableError(f"SQS delete_message failed: {exc}") from exc
        with self._lock:
            item = self._inflight.pop(receipt_handle, None)
            if item is not None:
                self._fault_state.pop(item.envelope.message_id, None)

    def ack(self, receipt_handle: str) -> None:
        """Delete acknowledged message from SQS."""
        self.acknowledge(receipt_handle)

    def nack(
        self,
        receipt_handle: str,
        reason: str,
        force_dlq: bool = False,
        *,
        retry_delay_seconds: float | None = None,
        allow_dlq: bool = True,
    ) -> bool:
        queue_url = self._require_queue_url()
        with self._lock:
            item = self._inflight.pop(receipt_handle, None)
            if item is not None:
                self._fault_state[item.envelope.message_id] = {
                    "remaining_transient_failures": item.remaining_transient_failures,
                    "is_poison": item.is_poison,
                    "crash_before_ack": item.crash_before_ack,
                }
        receive_count = item.receive_count if item is not None else 1
        should_dlq = force_dlq or (allow_dlq and receive_count >= self._settings.max_receive_count)

        try:
            if should_dlq and self._settings.dlq_url:
                if item is not None:
                    self._sqs().send_message(
                        QueueUrl=self._settings.dlq_url,
                        MessageBody=item.envelope.model_dump_json(),
                        MessageAttributes=self._build_attributes(
                            item.envelope, dlq_reason=reason
                        ),
                    )
                self._sqs().delete_message(QueueUrl=queue_url, ReceiptHandle=receipt_handle)
                if item is not None:
                    with self._lock:
                        self._fault_state.pop(item.envelope.message_id, None)
                return True

            vis_delay = (
                min(43200, max(1, int(math.ceil(retry_delay_seconds))))
                if retry_delay_seconds is not None and retry_delay_seconds > 0
                else 0
            )
            self._sqs().change_message_visibility(
                QueueUrl=queue_url,
                ReceiptHandle=receipt_handle,
                VisibilityTimeout=vis_delay,
            )
            return False
        except (ClientError, BotoCoreError) as exc:
            raise BrokerUnavailableError(f"SQS nack failed: {exc}") from exc

    def expire_visibility(self, *, force: bool = False) -> int:
        queue_url = self._require_queue_url()
        now = time.monotonic()
        with self._lock:
            handles = [
                h
                for h, item in self._inflight.items()
                if force or (
                    item.visibility_deadline is not None and item.visibility_deadline <= now
                )
            ]
        moved = 0
        for handle in handles:
            try:
                self._sqs().change_message_visibility(
                    QueueUrl=queue_url,
                    ReceiptHandle=handle,
                    VisibilityTimeout=0,
                )
            except (ClientError, BotoCoreError) as exc:
                raise BrokerUnavailableError(f"SQS expire_visibility failed: {exc}") from exc
            with self._lock:
                self._inflight.pop(handle, None)
            moved += 1
        return moved

    def replay_dlq(self, max_messages: int = 10, clear_faults: bool = True) -> list[str]:
        queue_url = self._require_queue_url()
        if not self._settings.dlq_url:
            return []

        replayed_ids: list[str] = []
        while len(replayed_ids) < max_messages:
            batch = min(10, max_messages - len(replayed_ids))
            try:
                resp = self._sqs().receive_message(
                    QueueUrl=self._settings.dlq_url,
                    MaxNumberOfMessages=batch,
                    AttributeNames=["ApproximateReceiveCount"],
                    MessageAttributeNames=["All"],
                )
            except (ClientError, BotoCoreError) as exc:
                raise BrokerUnavailableError(f"SQS replay_dlq receive failed: {exc}") from exc

            messages = resp.get("Messages", [])
            if not messages:
                break

            for raw_msg in messages:
                envelope = EventEnvelope.model_validate_json(raw_msg["Body"])
                if clear_faults:
                    with self._lock:
                        self._fault_state.pop(envelope.message_id, None)
                try:
                    self._sqs().send_message(
                        QueueUrl=queue_url,
                        MessageBody=envelope.model_dump_json(),
                        MessageAttributes=self._build_attributes(envelope),
                    )
                    self._sqs().delete_message(
                        QueueUrl=self._settings.dlq_url,
                        ReceiptHandle=raw_msg["ReceiptHandle"],
                    )
                except (ClientError, BotoCoreError) as exc:
                    raise BrokerUnavailableError(f"SQS replay_dlq transfer failed: {exc}") from exc
                replayed_ids.append(envelope.message_id)
        return replayed_ids

    def snapshot_depths(self) -> tuple[int, int, int]:
        queue_url = self._require_queue_url()
        try:
            q_attrs = self._sqs().get_queue_attributes(
                QueueUrl=queue_url,
                AttributeNames=[
                    "ApproximateNumberOfMessages",
                    "ApproximateNumberOfMessagesNotVisible",
                ],
            ).get("Attributes", {})
            ready = int(q_attrs.get("ApproximateNumberOfMessages", 0))
            inflight = int(q_attrs.get("ApproximateNumberOfMessagesNotVisible", 0))
            dlq = 0
            if self._settings.dlq_url:
                dlq_attrs = self._sqs().get_queue_attributes(
                    QueueUrl=self._settings.dlq_url,
                    AttributeNames=["ApproximateNumberOfMessages"],
                ).get("Attributes", {})
                dlq = int(dlq_attrs.get("ApproximateNumberOfMessages", 0))
            return ready, inflight, dlq
        except (ClientError, BotoCoreError) as exc:
            raise BrokerUnavailableError(f"SQS snapshot_depths failed: {exc}") from exc

    def list_dlq(self) -> list[dict[str, Any]]:
        if not self._settings.dlq_url:
            return []
        try:
            resp = self._sqs().receive_message(
                QueueUrl=self._settings.dlq_url,
                MaxNumberOfMessages=10,
                VisibilityTimeout=0,
                AttributeNames=["ApproximateReceiveCount"],
                MessageAttributeNames=["All"],
            )
        except (ClientError, BotoCoreError) as exc:
            raise BrokerUnavailableError(f"SQS list_dlq failed: {exc}") from exc

        entries: list[dict[str, Any]] = []
        for raw_msg in resp.get("Messages", []):
            envelope = EventEnvelope.model_validate_json(raw_msg["Body"])
            attrs = raw_msg.get("MessageAttributes", {})
            reason = attrs.get("dlq_reason", {}).get("StringValue")
            rc = int(raw_msg.get("Attributes", {}).get("ApproximateReceiveCount", 1))
            entries.append(
                {
                    "message_id": envelope.message_id,
                    "idempotency_key": envelope.idempotency_key,
                    "tenant_id": envelope.tenant_id,
                    "receive_count": rc,
                    "dlq_reason": reason,
                    "history": ["MOVED_TO_DLQ"],
                }
            )
        return entries

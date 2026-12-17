"""Event publisher validating envelopes and enqueuing single or duplicate deliveries."""

import json
from uuid import uuid4

from config.settings import MessagingSettings
from handlers.idempotency import redact_sensitive_fields
from handlers.queue_broker import InMemorySQSBroker
from platform_shared.logging import get_logger

from application.models import EventEnvelope, PublishMessageRequest, PublishResult


class EventPublisher:
    """Publishes validated events to the Phase 05 SQS-compatible broker."""

    def __init__(self, settings: MessagingSettings, broker: InMemorySQSBroker) -> None:
        self._settings = settings
        self._broker = broker
        self._logger = get_logger("05-messaging-events")

    def publish(self, req: PublishMessageRequest) -> PublishResult:
        """Enqueue 1 or more broker copies sharing the same business idempotency_key."""
        published_ids: list[str] = []
        safe_payload = redact_sensitive_fields(req.payload, self._settings.redact_keys)

        for _ in range(req.duplicate_count):
            envelope = EventEnvelope(
                message_id=str(uuid4()),
                idempotency_key=req.idempotency_key,
                tenant_id=req.tenant_id,
                event_type=req.event_type,
                payload=req.payload,
                correlation_id=req.correlation_id,
            )
            self._broker.enqueue(
                envelope,
                delay_seconds=req.delay_seconds,
                transient_failures=req.simulate_transient_failures,
                is_poison=req.simulate_poison,
                crash_before_ack=req.simulate_crash_before_ack,
            )
            published_ids.append(envelope.message_id)

        self._logger.info(
            json.dumps(
                {
                    "event": "messages_published",
                    "tenant_id": req.tenant_id,
                    "idempotency_key": req.idempotency_key,
                    "count": len(published_ids),
                    "payload": safe_payload,
                }
            )
        )
        return PublishResult(
            published_message_ids=published_ids,
            idempotency_key=req.idempotency_key,
            queue_name=self._settings.queue_name,
            enqueued_count=len(published_ids),
        )

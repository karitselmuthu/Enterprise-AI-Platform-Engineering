"""Deterministic contract unit tests for Phase 05 SQSEventBroker and settings selection."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import patch
from uuid import uuid4

import pytest
from application.main import create_messaging_app
from application.models import EventEnvelope
from botocore.exceptions import ClientError
from config.settings import MessagingConfigError, load_messaging_settings
from fastapi.testclient import TestClient
from handlers.queue_broker import (
    BrokerUnavailableError,
    InMemorySQSBroker,
    SQSEventBroker,
)


@dataclass
class _FakeSQSRecord:
    message_id: str
    body: str
    attributes: dict[str, dict[str, str]]
    receive_count: int = 0
    receipt_handle: str | None = None
    visible: bool = True


@dataclass
class _FakeSQSQueue:
    ready: list[_FakeSQSRecord] = field(default_factory=list)
    inflight: dict[str, _FakeSQSRecord] = field(default_factory=dict)


class _FakeSQSClient:
    """In-memory SQS client simulator supporting primary queue + DLQ operations."""

    def __init__(self, queue_url: str, dlq_url: str) -> None:
        self.queues: dict[str, _FakeSQSQueue] = {
            queue_url: _FakeSQSQueue(),
            dlq_url: _FakeSQSQueue(),
        }
        self.deleted_handles: list[tuple[str, str]] = []
        self.visibility_changes: list[tuple[str, str, int]] = []
        self.fail_next: ClientError | None = None

    def _maybe_fail(self) -> None:
        if self.fail_next is not None:
            err = self.fail_next
            self.fail_next = None
            raise err

    def send_message(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        q = self.queues[kwargs["QueueUrl"]]
        msg_id = f"sqs-{uuid4().hex[:8]}"
        q.ready.append(
            _FakeSQSRecord(
                message_id=msg_id,
                body=kwargs["MessageBody"],
                attributes=kwargs.get("MessageAttributes", {}),
            )
        )
        return {"MessageId": msg_id}

    def receive_message(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        q = self.queues[kwargs["QueueUrl"]]
        max_n = int(kwargs.get("MaxNumberOfMessages", 1))
        vis = kwargs.get("VisibilityTimeout")
        delivered: list[dict[str, Any]] = []
        remaining: list[_FakeSQSRecord] = []

        for rec in q.ready:
            if len(delivered) < max_n:
                rec.receive_count += 1
                handle = f"rh-{uuid4().hex[:10]}"
                rec.receipt_handle = handle
                if vis == 0:
                    remaining.append(rec)
                else:
                    q.inflight[handle] = rec
                delivered.append(
                    {
                        "MessageId": rec.message_id,
                        "ReceiptHandle": handle,
                        "Body": rec.body,
                        "Attributes": {"ApproximateReceiveCount": str(rec.receive_count)},
                        "MessageAttributes": rec.attributes,
                    }
                )
            else:
                remaining.append(rec)
        q.ready = remaining
        return {"Messages": delivered}

    def delete_message(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        url = kwargs["QueueUrl"]
        handle = kwargs["ReceiptHandle"]
        self.deleted_handles.append((url, handle))
        q = self.queues[url]
        q.inflight.pop(handle, None)
        q.ready = [r for r in q.ready if r.receipt_handle != handle]
        return {}

    def change_message_visibility(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        url = kwargs["QueueUrl"]
        handle = kwargs["ReceiptHandle"]
        timeout = int(kwargs["VisibilityTimeout"])
        self.visibility_changes.append((url, handle, timeout))
        q = self.queues[url]
        if timeout == 0 and handle in q.inflight:
            rec = q.inflight.pop(handle)
            rec.receipt_handle = None
            q.ready.append(rec)
        return {}

    def get_queue_attributes(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        q = self.queues[kwargs["QueueUrl"]]
        return {
            "Attributes": {
                "ApproximateNumberOfMessages": str(len(q.ready)),
                "ApproximateNumberOfMessagesNotVisible": str(len(q.inflight)),
            }
        }


@pytest.mark.unit
def test_messaging_settings_backend_validation() -> None:
    default_cfg = load_messaging_settings(env_overrides={})
    assert default_cfg.backend == "memory"

    sqs_cfg = load_messaging_settings(
        env_overrides={
            "MSG_BACKEND": "sqs",
            "MSG_QUEUE_URL": "https://sqs.us-east-1.amazonaws.com/123456789012/q",
            "MSG_DLQ_URL": "https://sqs.us-east-1.amazonaws.com/123456789012/q-dlq",
        }
    )
    assert sqs_cfg.backend == "sqs"
    assert sqs_cfg.idempotency_backend == "dynamodb"
    assert sqs_cfg.dlq_url.endswith("/q-dlq")

    sqs_sqlite_cfg = load_messaging_settings(
        env_overrides={
            "MSG_BACKEND": "sqs",
            "MSG_QUEUE_URL": "https://sqs.us-east-1.amazonaws.com/123456789012/q",
            "MSG_DLQ_URL": "https://sqs.us-east-1.amazonaws.com/123456789012/q-dlq",
            "MSG_IDEMPOTENCY_BACKEND": "sqlite",
        }
    )
    assert sqs_sqlite_cfg.idempotency_backend == "sqlite"

    with pytest.raises(MessagingConfigError):
        load_messaging_settings(env_overrides={"MSG_BACKEND": "kafka"})


@pytest.mark.unit
def test_sqs_broker_contract_ack_nack_dlq_replay_and_depths() -> None:
    q_url = "https://sqs.us-east-1.amazonaws.com/000000000000/events"
    dlq_url = "https://sqs.us-east-1.amazonaws.com/000000000000/events-dlq"
    cfg = load_messaging_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "MSG_BACKEND": "sqs",
            "MSG_QUEUE_URL": q_url,
            "MSG_DLQ_URL": dlq_url,
            "MSG_MAX_RECEIVE_COUNT": "2",
        }
    )
    fake_sqs = _FakeSQSClient(q_url, dlq_url)
    broker = SQSEventBroker(cfg, client=fake_sqs)

    env1 = EventEnvelope(
        idempotency_key="idem-ok",
        tenant_id="acme-fin",
        event_type="service.requested",
        payload={"ok": True},
    )
    broker.enqueue(env1)
    assert broker.snapshot_depths() == (1, 0, 0)

    msgs = broker.receive_messages(max_messages=5)
    assert len(msgs) == 1
    assert broker.snapshot_depths() == (0, 1, 0)
    broker.ack(msgs[0].receipt_handle or "")
    assert broker.snapshot_depths() == (0, 0, 0)
    assert len(fake_sqs.deleted_handles) == 1

    # Nack retry via ChangeMessageVisibility(0), then DLQ on max_receive_count
    env2 = EventEnvelope(
        idempotency_key="idem-retry",
        tenant_id="acme-fin",
        event_type="workflow.task.dispatched",
        payload={"step": 2},
    )
    broker.enqueue(env2)
    r1 = broker.receive_messages(max_messages=1)
    assert r1[0].receive_count == 1
    moved1 = broker.nack(r1[0].receipt_handle or "", reason="TRANSIENT")
    assert moved1 is False
    assert fake_sqs.visibility_changes[-1][2] == 0

    r2 = broker.receive_messages(max_messages=1)
    assert r2[0].receive_count == 2
    moved2 = broker.nack(r2[0].receipt_handle or "", reason="RETRIES_EXHAUSTED")
    assert moved2 is True
    assert broker.snapshot_depths() == (0, 0, 1)

    dlq_items = broker.list_dlq()
    assert len(dlq_items) == 1
    assert dlq_items[0]["idempotency_key"] == "idem-retry"
    assert dlq_items[0]["dlq_reason"] == "RETRIES_EXHAUSTED"

    replayed = broker.replay_dlq(max_messages=5, clear_faults=True)
    assert replayed == [env2.message_id]
    assert broker.snapshot_depths() == (1, 0, 0)


@pytest.mark.unit
def test_sqs_broker_selection_in_main_and_idempotency_preservation(tmp_path: Path) -> None:
    default_app = create_messaging_app(
        load_messaging_settings(
            env_overrides={"MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "default.db")}
        )
    )
    assert isinstance(default_app.state.container.broker, InMemorySQSBroker)

    q_url = "https://sqs.us-east-1.amazonaws.com/000000000000/events"
    dlq_url = "https://sqs.us-east-1.amazonaws.com/000000000000/events-dlq"
    sqs_cfg = load_messaging_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "MSG_BACKEND": "sqs",
            "MSG_QUEUE_URL": q_url,
            "MSG_DLQ_URL": dlq_url,
            "MSG_IDEMPOTENCY_BACKEND": "sqlite",
            "MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "sqs.db"),
        }
    )
    fake_sqs = _FakeSQSClient(q_url, dlq_url)

    with patch("handlers.queue_broker.boto3.client", return_value=fake_sqs):
        sqs_app = create_messaging_app(sqs_cfg)
        assert isinstance(sqs_app.state.container.broker, SQSEventBroker)

        client = TestClient(sqs_app)
        assert client.get("/ready").status_code == 200

        pub = client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "workflow.task.dispatched",
                "idempotency_key": "sqs-dedup-1",
                "payload": {"order": "ORD-1"},
                "duplicate_count": 2,
            },
        )
        assert pub.status_code == 202

        consumed = client.post("/messages/consume", json={"max_messages": 10})
        assert consumed.status_code == 200
        outcomes = [o["outcome"] for o in consumed.json()["outcomes"]]
        assert outcomes == ["PROCESSED", "DUPLICATE_SKIPPED"]

        metrics = client.get("/metrics").json()
        assert metrics["business_outcomes_applied"] == 1
        assert metrics["duplicates_prevented"] == 1

    # ClientError maps cleanly to BrokerUnavailableError
    fake_sqs.fail_next = ClientError(
        {"Error": {"Code": "ServiceUnavailable", "Message": "SQS down"}},
        "SendMessage",
    )
    broker = SQSEventBroker(sqs_cfg, client=fake_sqs)
    with pytest.raises(BrokerUnavailableError):
        broker.enqueue(
            EventEnvelope(
                idempotency_key="err-1",
                tenant_id="acme-fin",
                event_type="service.requested",
            )
        )

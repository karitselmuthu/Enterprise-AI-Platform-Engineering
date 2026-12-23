"""Opt-in AWS Sandbox integration test for Phase 05 SQSEventBroker."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
from application.models import EventEnvelope
from config.settings import load_messaging_settings
from handlers.queue_broker import SQSEventBroker


@pytest.mark.integration
@pytest.mark.aws_sandbox
@pytest.mark.skipif(
    os.getenv("RUN_AWS_SANDBOX_TESTS") != "1",
    reason="Set RUN_AWS_SANDBOX_TESTS=1 with valid AWS credentials and MSG_QUEUE_URL to run.",
)
def test_aws_sqs_sandbox_roundtrip() -> None:
    cfg = load_messaging_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "AWS_DEFAULT_REGION": os.getenv("AWS_DEFAULT_REGION", "ap-south-1"),
            "MSG_BACKEND": "sqs",
            "MSG_QUEUE_URL": os.environ["MSG_QUEUE_URL"],
            "MSG_DLQ_URL": os.getenv("MSG_DLQ_URL", ""),
        }
    )
    broker = SQSEventBroker(cfg)
    idem = f"sandbox-{uuid4().hex[:8]}"
    env = EventEnvelope(
        idempotency_key=idem,
        tenant_id="sandbox-tenant",
        event_type="service.requested",
        payload={"probe": True},
    )
    broker.enqueue(env)

    received = broker.receive_messages(max_messages=10)
    matched = [m for m in received if m.envelope.idempotency_key == idem]
    assert len(matched) == 1
    broker.ack(matched[0].receipt_handle or "")

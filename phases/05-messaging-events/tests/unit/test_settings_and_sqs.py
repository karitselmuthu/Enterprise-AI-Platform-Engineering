"""Unit tests for Phase 05 settings loading, IdempotencyLedger, and SQSAdapter."""

from pathlib import Path

import pytest
from application.models import EventEnvelope
from config.settings import MessagingConfigError, load_messaging_settings
from handlers.idempotency import IdempotencyLedger
from handlers.queue_broker import SQSAdapter


@pytest.mark.unit
def test_settings_ledger_and_sqs_adapter() -> None:
    cfg = load_messaging_settings(
        env_overrides={
            "MSG_PORT": "8095",
            "MSG_MAX_RECEIVE_COUNT": "4",
            "MSG_QUEUE_URL": "http://localhost:4566/000000000000/eaipe-events",
        }
    )
    assert cfg.port == 8095
    assert cfg.max_receive_count == 4

    calls = 0

    def _side_effect(env: EventEnvelope) -> dict:
        nonlocal calls
        calls += 1
        return {"id": env.idempotency_key}

    ledger = IdempotencyLedger(side_effect_callback=_side_effect)
    e1 = EventEnvelope(
        idempotency_key="u-1",
        tenant_id="acme-fin",
        event_type="service.requested",
        payload={"ok": True},
    )
    e2 = EventEnvelope(
        idempotency_key="u-1",
        tenant_id="acme-fin",
        event_type="service.requested",
        payload={"ok": True},
    )
    _, skipped1 = ledger.execute_idempotent(e1, worker_used="primary-consumer")
    _, skipped2 = ledger.execute_idempotent(e2, worker_used="primary-consumer")
    assert skipped1 is False
    assert skipped2 is True
    assert calls == 1
    assert ledger.duplicates_prevented() == 1

    sent = {}

    class _FakeSQS:
        def send_message(self, **kwargs):
            sent.update(kwargs)
            return {"MessageId": "sqs-msg-1"}

    adapter = SQSAdapter(cfg, client=_FakeSQS())
    resp = adapter.send_event(e1)
    assert resp["MessageId"] == "sqs-msg-1"
    assert sent["MessageAttributes"]["idempotency_key"]["StringValue"] == "u-1"


@pytest.mark.unit
def test_missing_yaml_raises_config_error(tmp_path: Path) -> None:
    with pytest.raises(MessagingConfigError):
        load_messaging_settings(config_path=tmp_path / "missing.yaml")

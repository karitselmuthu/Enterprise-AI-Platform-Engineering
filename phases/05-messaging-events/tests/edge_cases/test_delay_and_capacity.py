"""Edge-case tests for delayed delivery, queue capacity caps, and empty polls."""

import time
from pathlib import Path

import pytest
from application.main import create_messaging_app
from config.settings import load_messaging_settings
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_delayed_message_becomes_visible_after_delay(client: TestClient) -> None:
    pub = client.post(
        "/messages/publish",
        json={
            "tenant_id": "acme-fin",
            "event_type": "notification.dispatch",
            "idempotency_key": "delayed-001",
            "payload": {"msg": "later"},
            "delay_seconds": 0.08,
        },
    )
    assert pub.status_code == 202
    early = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert early["received"] == 0

    time.sleep(0.09)
    later = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert later["received"] == 1
    assert later["outcomes"][0]["outcome"] == "PROCESSED"


@pytest.mark.edge_case
def test_queue_capacity_saturation_returns_503(tmp_path: Path) -> None:
    cfg = load_messaging_settings(
        env_overrides={
            "MSG_MAX_QUEUE_DEPTH": "1",
            "MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "cap.db"),
        }
    )
    capped = TestClient(create_messaging_app(cfg))
    p1 = capped.post(
        "/messages/publish",
        json={
            "tenant_id": "acme-fin",
            "event_type": "service.requested",
            "idempotency_key": "cap-1",
            "payload": {"x": 1},
        },
    )
    assert p1.status_code == 202
    p2 = capped.post(
        "/messages/publish",
        json={
            "tenant_id": "acme-fin",
            "event_type": "service.requested",
            "idempotency_key": "cap-2",
            "payload": {"x": 2},
        },
    )
    assert p2.status_code == 503
    assert p2.json()["error_code"] == "QUEUE_CAPACITY_EXCEEDED"

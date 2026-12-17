"""Failure-injection tests: consumer crash before ACK, poison DLQ, and retry exhaustion."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failure_injection
def test_retry_exhaustion_poison_dlq_and_broker_outage(
    client: TestClient, messaging_app
) -> None:
    # 1. Poison message quarantines immediately to DLQ without blocking valid messages
    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "service.requested",
                "idempotency_key": "poison-01",
                "payload": {"bad": True},
                "simulate_poison": True,
            },
        ).status_code
        == 202
    )
    # 2. Message failing 3 times hits max_receive_count=3 and routes to DLQ
    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "service.requested",
                "idempotency_key": "exhaust-01",
                "payload": {"retry": True},
                "simulate_transient_failures": 3,
            },
        ).status_code
        == 202
    )

    # First poll: poison -> DLQ; exhaust -> RETRY_REQUEUED (attempt 1)
    c1 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert [o["outcome"] for o in c1["outcomes"]] == ["MOVED_TO_DLQ", "RETRY_REQUEUED"]

    # Second & third polls exhaust retries -> MOVED_TO_DLQ
    c2 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c2["outcomes"][0]["outcome"] == "RETRY_REQUEUED"
    c3 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c3["outcomes"][0]["outcome"] == "MOVED_TO_DLQ"
    assert client.get("/metrics").json()["dlq_depth"] == 2

    # Broker outage surfaces 503 on /ready and /publish
    messaging_app.state.container.broker.set_available(False)
    assert client.get("/ready").status_code == 503
    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "service.requested",
                "idempotency_key": "down-01",
                "payload": {},
            },
        ).status_code
        == 503
    )


@pytest.mark.failure_injection
def test_consumer_crash_before_ack_and_visibility_expiry_dedup(client: TestClient) -> None:
    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "state.checkpoint.saved",
                "idempotency_key": "crash-before-ack-01",  # gitleaks:allow
                "payload": {"ckpt": 2},
                "simulate_crash_before_ack": True,
            },
        ).status_code
        == 202
    )

    # Crash after side effect before ACK -> message remains inflight, outcome applied once
    c1 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c1["outcomes"][0]["outcome"] == "CRASHED_BEFORE_ACK"
    assert client.get("/metrics").json()["inflight_depth"] == 1
    assert client.get("/metrics").json()["business_outcomes_applied"] == 1

    # Visibility timeout expires -> redelivered -> idempotency skips duplicate side effect
    assert client.post("/queue/expire-visibility").json()["requeued_or_dlq_moved"] == 1
    c2 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c2["outcomes"][0]["outcome"] == "DUPLICATE_SKIPPED"
    metrics = client.get("/metrics").json()
    assert metrics["business_outcomes_applied"] == 1
    assert metrics["duplicates_prevented"] == 1
    assert metrics["ready_depth"] == 0
    assert metrics["inflight_depth"] == 0

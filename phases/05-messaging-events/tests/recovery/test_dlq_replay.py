"""Recovery tests for transient recovery and safe DLQ replay."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_dlq_replay_recovers_failed_message_without_duplication(client: TestClient) -> None:
    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "service.requested",
                "idempotency_key": "replay-msg-01",
                "payload": {"job": "recover"},
                "simulate_transient_failures": 5,
            },
        ).status_code
        == 202
    )

    for _ in range(3):
        client.post("/messages/consume", json={"max_messages": 10})
    assert client.get("/metrics").json()["dlq_depth"] == 1
    assert len(client.get("/dlq").json()["messages"]) == 1

    replayed = client.post("/dlq/replay", json={"max_messages": 10, "clear_faults": True})
    assert replayed.status_code == 200
    assert replayed.json()["replayed_count"] == 1
    assert client.get("/metrics").json()["dlq_depth"] == 0

    cons = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert cons["outcomes"][0]["outcome"] == "PROCESSED"
    assert client.get("/metrics").json()["business_outcomes_applied"] == 1

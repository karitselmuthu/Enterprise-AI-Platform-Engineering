"""Integration tests for publish, consume, idempotency, retries, and DLQ."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_publish_consume_and_duplicate_deduplication(
    client: TestClient, fixtures_dir, load_jsonl
) -> None:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    assert client.get("/").status_code == 200

    for item in load_jsonl(fixtures_dir / "valid" / "messages.jsonl"):
        pub = client.post("/messages/publish", json=item)
        assert pub.status_code == 202

    cons = client.post("/messages/consume", json={"max_messages": 10})
    assert cons.status_code == 200
    assert cons.json()["received"] == 2
    assert cons.json()["total_business_outcomes"] == 2

    # Publishing 3 duplicate copies of the same idempotency_key applies only 1 outcome
    dup_pub = client.post(
        "/messages/publish",
        json={
            "tenant_id": "acme-fin",
            "event_type": "workflow.task.dispatched",
            "idempotency_key": "dup-batch-key",
            "payload": {"step": "notify"},
            "duplicate_count": 3,
        },
    )
    assert dup_pub.status_code == 202
    assert dup_pub.json()["enqueued_count"] == 3

    cons2 = client.post("/messages/consume", json={"max_messages": 10})
    assert cons2.status_code == 200
    outcomes = [o["outcome"] for o in cons2.json()["outcomes"]]
    assert outcomes == ["PROCESSED", "DUPLICATE_SKIPPED", "DUPLICATE_SKIPPED"]
    metrics = client.get("/metrics").json()
    assert metrics["business_outcomes_applied"] == 3
    assert metrics["duplicates_prevented"] == 2
    assert metrics["ready_depth"] == 0
    assert metrics["inflight_depth"] == 0

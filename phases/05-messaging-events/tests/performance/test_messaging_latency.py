"""Performance test verifying P95 publish + consume latency."""

import time

import pytest
from config.settings import MessagingSettings
from fastapi.testclient import TestClient


@pytest.mark.performance
def test_50_publish_consume_cycles_meet_p95_target(
    client: TestClient, messaging_settings: MessagingSettings
) -> None:
    latencies_ms: list[float] = []
    for idx in range(50):
        start = time.perf_counter()
        pub = client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-perf",
                "event_type": "service.requested",
                "idempotency_key": f"perf-{idx}",
                "payload": {"seq": idx},
            },
        )
        cons = client.post("/messages/consume", json={"max_messages": 1})
        elapsed = (time.perf_counter() - start) * 1000.0
        assert pub.status_code == 202 and cons.status_code == 200
        latencies_ms.append(elapsed)

    latencies_ms.sort()
    p95 = latencies_ms[int(0.95 * len(latencies_ms)) - 1]
    assert p95 <= messaging_settings.p95_publish_consume_ms

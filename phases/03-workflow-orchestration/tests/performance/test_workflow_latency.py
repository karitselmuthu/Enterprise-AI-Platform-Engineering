"""Performance test verifying local 5-step workflow P95 latency."""

import time

import pytest
from fastapi.testclient import TestClient


@pytest.mark.performance
def test_50_workflows_meet_p95_latency_target(client: TestClient, workflow_settings) -> None:
    latencies_ms: list[float] = []
    for idx in range(50):
        start = time.perf_counter()
        resp = client.post(
            "/executions",
            json={
                "tenant_id": "acme-perf",
                "actor_id": "perf-runner",
                "category": "knowledge-query",
                "payload": {"seq": idx},
            },
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        assert resp.status_code == 200
        latencies_ms.append(elapsed_ms)

    latencies_ms.sort()
    p95 = latencies_ms[int(0.95 * len(latencies_ms)) - 1]
    assert p95 <= workflow_settings.p95_workflow_latency_ms

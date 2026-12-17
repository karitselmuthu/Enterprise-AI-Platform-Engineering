"""Performance tests measuring Phase 08 router latency across task classes."""

import math

import pytest
from fastapi.testclient import TestClient


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[idx]


@pytest.mark.performance
def test_router_p95_latency_stays_within_target(client: TestClient) -> None:
    latencies: list[float] = []
    for task_class in ("classification", "summarization", "rag-qa", "reasoning") * 5:
        res = client.post(
            "/inference/complete",
            json={
                "tenant_id": "perf-tenant",
                "task_class": task_class,
                "prompt": "Measure normalized routing overhead and token usage.",
            },
        )
        assert res.status_code == 200
        latencies.append(res.json()["latency_ms"])

    assert _p95(latencies) < 35.0

"""Performance tests checking multi-tool agent loop latency P95."""

import math

import pytest
from fastapi.testclient import TestClient


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[idx]


@pytest.mark.performance
def test_agent_multi_tool_runs_stay_within_p95_target(client: TestClient) -> None:
    latencies: list[float] = []
    for _ in range(15):
        res = client.post(
            "/agent/runs",
            json={
                "tenant_id": "perf-tenant",
                "goal": "Check ticket INC-1042 and compute SLA credit.",
            },
        )
        assert res.status_code == 200
        assert res.json()["status"] == "COMPLETED"
        latencies.append(res.json()["latency_ms"])

    assert _p95(latencies) < 50.0

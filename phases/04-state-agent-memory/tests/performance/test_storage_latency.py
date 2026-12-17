"""Performance test verifying local state put/get latency target."""

import time

import pytest
from config.settings import StateSettings
from fastapi.testclient import TestClient


@pytest.mark.performance
def test_50_state_put_get_cycles_meet_p95_target(
    client: TestClient, state_settings: StateSettings
) -> None:
    latencies_ms: list[float] = []
    for idx in range(50):
        start = time.perf_counter()
        put_r = client.put(
            f"/state/acme-perf/k-{idx}",
            json={"data": {"seq": idx}},
        )
        get_r = client.get(f"/state/acme-perf/k-{idx}")
        elapsed = (time.perf_counter() - start) * 1000.0
        assert put_r.status_code == 200 and get_r.status_code == 200
        latencies_ms.append(elapsed)

    latencies_ms.sort()
    p95 = latencies_ms[int(0.95 * len(latencies_ms)) - 1]
    assert p95 <= state_settings.p95_operation_latency_ms

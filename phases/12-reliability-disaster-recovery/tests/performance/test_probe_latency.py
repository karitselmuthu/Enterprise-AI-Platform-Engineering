"""Performance tests verifying P95 DR health probe latency under 15 ms."""

import statistics
import time

from fastapi.testclient import TestClient


def test_health_probe_p95_under_15ms(client: TestClient) -> None:
    latencies: list[float] = []
    for _ in range(40):
        t0 = time.perf_counter()
        resp = client.post("/dr/probe", json={"region": "primary", "healthy": True})
        assert resp.status_code == 200
        latencies.append((time.perf_counter() - t0) * 1000.0)

    p95 = statistics.quantiles(latencies, n=20)[18]
    assert p95 < 15.0, f"Expected P95 < 15ms, got {p95:.2f}ms"

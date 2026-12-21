"""Performance test verifying Gate E P95 end-to-end execution under 250 ms."""

import statistics
import time

from fastapi.testclient import TestClient


def test_gate_e_p95_under_250ms(client: TestClient) -> None:
    times_ms: list[float] = []
    for idx in range(20):
        t0 = time.perf_counter()
        resp = client.post(
            "/platform/execute",
            json={"correlation_id": f"corr-gate-e-perf-{idx}"},
        )
        assert resp.status_code == 200 and resp.json()["status"] == "COMPLETED"
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    p95 = statistics.quantiles(times_ms, n=20)[18]
    assert p95 < 250.0, f"Expected Gate E P95 < 250ms, got {p95:.2f}ms"

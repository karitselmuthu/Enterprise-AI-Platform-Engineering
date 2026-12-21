"""Performance tests validating P95 telemetry ingestion under 15 ms."""

import statistics
import time

from fastapi.testclient import TestClient


def test_trace_ingestion_p95_under_15ms(client: TestClient) -> None:
    times_ms: list[float] = []
    for idx in range(40):
        t0 = time.perf_counter()
        resp = client.post(
            "/telemetry/traces",
            json={
                "correlation_id": f"corr-perf-{idx}",
                "layer": "11-observability-agentops",
                "operation": "perf.probe",
                "status": "OK",
                "latency_ms": 1.2,
                "prompt_version": "prompt-v1.2",
            },
        )
        assert resp.status_code == 200
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    p95 = statistics.quantiles(times_ms, n=20)[18]
    assert p95 < 15.0, f"Expected P95 < 15ms, got {p95:.2f}ms"

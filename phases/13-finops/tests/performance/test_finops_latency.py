"""Performance tests verifying P95 FinOps cost recording under 15 ms."""

import statistics
import time

from fastapi.testclient import TestClient


def test_finops_usage_recording_p95_under_15ms(client: TestClient) -> None:
    times_ms: list[float] = []
    for idx in range(40):
        t0 = time.perf_counter()
        resp = client.post(
            "/finops/usage",
            json={
                "correlation_id": f"corr-perf-{idx}",
                "tenant_id": "acme-fin",
                "workload": "perf-probe",
                "environment": "local",
                "model_id": "fast-lite",
                "input_tokens": 100,
                "output_tokens": 50,
            },
        )
        assert resp.status_code == 200
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    p95 = statistics.quantiles(times_ms, n=20)[18]
    assert p95 < 15.0, f"Expected P95 < 15ms, got {p95:.2f}ms"

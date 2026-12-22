"""Performance tests asserting Gate F closed-loop P95 latency stays under 350ms."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.performance
def test_gate_f_end_to_end_p95_under_350ms(sdlc_client: TestClient) -> None:
    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))
    latencies: list[float] = []
    for idx in range(5):
        res = sdlc_client.post(
            "/sdlc/pipeline/execute",
            json={**payload, "correlation_id": f"corr-gate-f-perf-{idx}"},
        ).json()
        assert res["status"] == "COMPLETED"
        latencies.append(res["latency_ms"])

    latencies.sort()
    p95 = latencies[int(0.95 * (len(latencies) - 1))]
    assert p95 < 350.0, f"Observed P95={p95}ms exceeds 350ms target"

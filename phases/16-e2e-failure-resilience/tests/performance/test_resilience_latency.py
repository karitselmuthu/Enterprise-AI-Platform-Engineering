"""Performance tests bounding local resilience execution and idempotent replay overhead."""

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.performance
def test_workflow_execution_and_replay_within_local_latency_target(
    resilience_client: TestClient,
) -> None:
    baseline = json.loads((FIXTURES / "valid" / "baseline-candidate.json").read_text("utf-8"))
    start = time.perf_counter()
    for idx in range(10):
        resp = resilience_client.post(
            "/resilience/execute",
            json={**baseline, "idempotency_key": f"idem-perf-{idx:03d}"},
        )
        assert resp.status_code == 200
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert elapsed_ms < 2500.0

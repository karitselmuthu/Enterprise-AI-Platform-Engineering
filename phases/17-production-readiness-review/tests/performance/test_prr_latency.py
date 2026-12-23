"""Performance tests verifying repeated monorepo PRR evaluation completes fast locally."""

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.performance
def test_inventory_and_prr_evaluation_within_latency_budget(prr_client: TestClient) -> None:
    req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    start = time.perf_counter()
    for _ in range(5):
        res = prr_client.post("/prr/evaluate", json=req)
        assert res.status_code == 200
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert elapsed_ms < 2500.0

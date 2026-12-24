"""Traces must report measured latency for each step so the slow one can be found."""

import time

import httpx
import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_slow_step_is_visible_in_the_trace(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    runtime = client.app.state.container.runtime
    rag = runtime.clients["07"]
    original = rag.post

    def _slow_post(url: str, **kwargs: object) -> httpx.Response:
        time.sleep(0.12)
        return original(url, **kwargs)

    monkeypatch.setattr(rag, "post", _slow_post)
    res = client.post("/platform/execute", json={"correlation_id": "corr-slow-rag"}).json()
    assert res["status"] == "COMPLETED"

    spans = (
        runtime.clients["11"]
        .get("/telemetry/traces", params={"correlation_id": "corr-slow-rag"})
        .json()["traces"]
    )
    request = next(s for s in spans if s["operation"] == "platform.execute")
    steps = [s for s in spans if s["attributes"]["parent_operation"] == "platform.execute"]

    slowest = max(steps, key=lambda s: s["latency_ms"])
    assert slowest["operation"] == "rag.retrieve"
    assert slowest["latency_ms"] >= 110.0
    assert request["latency_ms"] >= slowest["latency_ms"]
    assert {s["layer"][:2] for s in steps} == {f"{n:02d}" for n in range(1, 14)}

    metrics = client.get("/platform/status").json()["telemetry_metrics"]
    assert metrics["p95_latency_ms"] == request["latency_ms"]

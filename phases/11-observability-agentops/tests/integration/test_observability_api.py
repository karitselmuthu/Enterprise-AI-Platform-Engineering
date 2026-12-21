"""Integration tests for trace correlation, metrics aggregation, and prompt registration."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_trace_ingestion_correlation_lookup_and_metrics(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "healthy"
    assert client.get("/ready").json()["status"] == "ready"

    traces = json.loads((FIXTURES / "traces" / "sample-traces.json").read_text("utf-8"))
    for span in traces:
        resp = client.post("/telemetry/traces", json=span)
        assert resp.status_code == 200
        assert resp.headers["x-correlation-id"] == span["correlation_id"]

    filtered = client.get(
        "/telemetry/traces", params={"correlation_id": "corr-trace-normal"}
    ).json()
    assert filtered["count"] == 1
    assert filtered["traces"][0]["prompt_version"] == "prompt-v1.2"

    reg = client.post("/prompts/register", json={"version": "prompt-v2.0"})
    assert reg.status_code == 200
    assert "prompt-v2.0" in reg.json()["active_prompt_versions"]

    metrics = client.get("/metrics").json()
    assert metrics["exported_count"] == 3
    assert metrics["buffered_count"] == 0

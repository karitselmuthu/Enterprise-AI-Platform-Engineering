"""Edge-case tests for exporter buffer cap and drop accounting."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_buffer_capacity_tracks_dropped_events_during_prolonged_outage(client: TestClient) -> None:
    client.post("/telemetry/exporter/toggle", json={"exporter_outage": True})
    for idx in range(12):
        resp = client.post(
            "/telemetry/traces",
            json={
                "correlation_id": f"corr-overflow-{idx}",
                "layer": "11-observability-agentops",
                "operation": "edge.burst",
                "status": "OK",
                "latency_ms": 1.0,
                "prompt_version": "prompt-v1.2",
            },
        )
        assert resp.status_code == 200 and resp.json()["buffered"] is True

    metrics = client.get("/metrics").json()
    assert metrics["buffered_count"] == 10
    assert metrics["dropped_count"] == 2

"""Failure injection tests verifying exporter outage handling."""

from fastapi.testclient import TestClient


def test_exporter_outage_switches_readiness_and_buffers_events(client: TestClient) -> None:
    toggled = client.post("/telemetry/exporter/toggle", json={"exporter_outage": True})
    assert toggled.status_code == 200 and toggled.json()["exporter_outage"] is True
    assert client.get("/ready").json()["status"] == "buffering"

    span = client.post(
        "/telemetry/traces",
        json={
            "correlation_id": "corr-outage-1",
            "layer": "09-agent-runtime-tools",
            "operation": "agent.runs",
            "status": "ERROR",
            "latency_ms": 200.0,
            "prompt_version": "prompt-v1.2",
        },
    )
    assert span.status_code == 200
    assert span.json()["buffered"] is True
    assert client.get("/telemetry/traces").json()["count"] == 0
    assert client.get("/metrics").json()["error_count"] == 1

"""Recovery tests confirming buffered telemetry flushes once exporter recovers."""

from fastapi.testclient import TestClient


def test_buffered_spans_flush_cleanly_upon_exporter_restoration(client: TestClient) -> None:
    client.post("/telemetry/exporter/toggle", json={"exporter_outage": True})
    for idx in range(3):
        client.post(
            "/telemetry/traces",
            json={
                "correlation_id": f"corr-rec-{idx}",
                "layer": "10-security-governance",
                "operation": "policies.evaluate",
                "status": "OK",
                "latency_ms": 2.5,
                "prompt_version": "prompt-v1.2",
            },
        )
    assert client.get("/metrics").json()["buffered_count"] == 3

    restored = client.post("/telemetry/exporter/toggle", json={"exporter_outage": False})
    assert restored.status_code == 200
    assert restored.json()["flushed_count"] == 3
    assert client.get("/ready").json()["status"] == "ready"
    assert client.get("/metrics").json()["exported_count"] == 3
    assert client.get("/metrics").json()["buffered_count"] == 0

"""Failover tests verifying evaluations continue while telemetry buffers."""

from fastapi.testclient import TestClient


def test_evaluations_still_execute_while_telemetry_exporter_buffers(client: TestClient) -> None:
    client.post("/telemetry/exporter/toggle", json={"exporter_outage": True})
    ev = client.post(
        "/evaluations/run",
        json={
            "correlation_id": "corr-failover-eval",
            "prompt_version": "prompt-v1.2",
            "answer_text": "Grounded ticket resolution complete with clear explanation.",
            "grounded": True,
            "latency_ms": 45.0,
            "status": "OK",
        },
    )
    assert ev.status_code == 200 and ev.json()["passed"] is True

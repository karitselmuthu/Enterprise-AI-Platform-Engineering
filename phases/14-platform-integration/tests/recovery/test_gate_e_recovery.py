"""Integrated recovery tests verifying restoration after cross-layer outages."""

from fastapi.testclient import TestClient


def test_gate_e_recovers_primary_region_and_models_cleanly(client: TestClient) -> None:
    client.post("/platform/faults/toggle", json={"target_phase": "08", "fault_active": True})
    client.post("/platform/faults/toggle", json={"target_phase": "12", "fault_active": True})
    assert client.get("/platform/status").json()["status"] == "degraded"

    client.post("/platform/faults/toggle", json={"target_phase": "08", "fault_active": False})
    client.post("/platform/faults/toggle", json={"target_phase": "12", "fault_active": False})
    assert client.get("/platform/status").json()["status"] == "ready"

    ok = client.post("/platform/execute", json={"correlation_id": "corr-gate-e-rec"}).json()
    assert ok["status"] == "COMPLETED"
    assert ok["dr_region"] == "us-east-1"

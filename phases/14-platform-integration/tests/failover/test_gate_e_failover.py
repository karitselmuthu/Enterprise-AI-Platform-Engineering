"""Failover tests verifying Gate E tracks DR shift cleanly and degrades exporter safely."""

from fastapi.testclient import TestClient


def test_gate_e_dr_failover_and_exporter_outage_continuity(client: TestClient) -> None:
    client.post("/platform/faults/toggle", json={"target_phase": "12", "fault_active": True})
    client.post("/platform/faults/toggle", json={"target_phase": "11", "fault_active": True})

    res = client.post("/platform/execute", json={"correlation_id": "corr-gate-e-fo"}).json()
    assert res["status"] == "COMPLETED"
    assert res["dr_region"] == "us-west-2"
    assert client.get("/platform/status").json()["telemetry_metrics"]["buffered_count"] >= 1

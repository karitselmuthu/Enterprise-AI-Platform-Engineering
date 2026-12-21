"""Cross-boundary failure injection tests for Gate E platform composition."""

from fastapi.testclient import TestClient


def test_model_outage_and_policy_outage_produce_controlled_failures(client: TestClient) -> None:
    # 1. Policy engine outage (Phase 10) fails closed before any downstream side effects
    client.post("/platform/faults/toggle", json={"target_phase": "10", "fault_active": True})
    pol_down = client.post("/platform/execute", json={"correlation_id": "corr-fault-10"}).json()
    assert pol_down["status"] == "FAILED"
    assert pol_down["reason_code"] == "POLICY_ENGINE_UNAVAILABLE"
    assert pol_down["layers_executed"] == ["01", "10"]

    client.post("/platform/faults/toggle", json={"target_phase": "10", "fault_active": False})

    # 2. All Phase 08 models unavailable after retrieval -> controlled FAILED + error trace
    client.post("/platform/faults/toggle", json={"target_phase": "08", "fault_active": True})
    mod_down = client.post("/platform/execute", json={"correlation_id": "corr-fault-08"}).json()
    assert mod_down["status"] == "FAILED"
    assert mod_down["reason_code"] == "PROVIDER_UNAVAILABLE"
    assert "07" in mod_down["layers_executed"] and "09" not in mod_down["layers_executed"]
    assert client.get("/platform/status").json()["telemetry_metrics"]["error_count"] >= 1

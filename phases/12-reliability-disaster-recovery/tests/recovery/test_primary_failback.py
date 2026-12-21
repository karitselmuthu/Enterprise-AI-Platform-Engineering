"""Recovery validation tests confirming RTO/RPO targets and failback after failover."""

from fastapi.testclient import TestClient


def test_failover_then_primary_recovery_meets_rto_and_rpo(client: TestClient) -> None:
    s1 = client.post("/dr/snapshots", json={"workload_id": "core", "state": {"v": 1}}).json()
    s2 = client.post("/dr/snapshots", json={"workload_id": "core", "state": {"v": 2}}).json()

    client.post("/dr/probe", json={"region": "primary", "healthy": False})
    client.post("/dr/probe", json={"region": "primary", "healthy": False})
    assert client.get("/dr/status").json()["failover_active"] is True

    # Recover using verified latest checkpoint s2
    rec = client.post(
        "/dr/recover",
        json={
            "snapshot_id": s2["snapshot_id"],
            "restore_primary_health": True,
            "simulated_delay_ms": 4.0,
        },
    ).json()
    assert rec["recovered"] is True
    assert rec["active_region"] == "us-east-1"
    assert rec["rto_met"] is True
    assert rec["rpo_met"] is True
    assert s1["snapshot_id"] != s2["snapshot_id"]
    assert client.get("/dr/status").json()["active_state"] == {"v": 2}

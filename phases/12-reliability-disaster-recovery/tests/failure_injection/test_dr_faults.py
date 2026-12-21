"""Failure-injection tests for corrupt backups and dual-region simultaneous outage."""

from fastapi.testclient import TestClient


def test_corrupt_backup_blocked_and_dual_region_outage_returns_503(client: TestClient) -> None:
    snap = client.post("/dr/snapshots", json={"workload_id": "core", "state": {"seq": 99}}).json()
    client.post("/dr/snapshots/corrupt", json={"snapshot_id": snap["snapshot_id"]})
    corrupt_rec = client.post("/dr/recover", json={"snapshot_id": snap["snapshot_id"]})
    assert corrupt_rec.status_code == 422
    assert corrupt_rec.json()["detail"]["error_code"] == "CHECKSUM_MISMATCH"

    client.post("/dr/probe", json={"region": "secondary", "healthy": False})
    both_down = client.post("/dr/probe", json={"region": "primary", "healthy": False})
    assert both_down.status_code == 503
    assert both_down.json()["detail"]["error_code"] == "ALL_REGIONS_UNAVAILABLE"
    assert client.get("/ready").json()["status"] == "unavailable"

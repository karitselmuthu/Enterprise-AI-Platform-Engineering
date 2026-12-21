"""Security tests verifying corrupt snapshots cannot poison live state on restore."""

from fastapi.testclient import TestClient


def test_tampered_backup_never_overwrites_active_state(client: TestClient) -> None:
    snap = client.post(
        "/dr/snapshots", json={"workload_id": "core", "state": {"trusted": True}}
    ).json()
    client.post("/dr/snapshots/corrupt", json={"snapshot_id": snap["snapshot_id"]})
    blocked = client.post("/dr/recover", json={"snapshot_id": snap["snapshot_id"]})
    assert blocked.status_code == 422
    assert client.get("/dr/status").json()["active_state"] == {"trusted": True}

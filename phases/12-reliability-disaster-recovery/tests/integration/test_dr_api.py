"""Integration tests for DR snapshot creation, status, and failback lifecycle."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_snapshot_status_and_recovery_lifecycle(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "healthy"
    assert client.get("/ready").json()["active_region"] == "us-east-1"

    snap_in = json.loads((FIXTURES / "valid" / "snapshot.json").read_text("utf-8"))
    snap = client.post("/dr/snapshots", json=snap_in).json()
    assert snap["replicated_region"] == "us-west-2"

    status = client.get("/dr/status").json()
    assert status["snapshot_count"] == 1
    assert status["active_state"]["mode"] == "active"

    rec = client.post(
        "/dr/recover",
        json={"snapshot_id": snap["snapshot_id"], "simulated_delay_ms": 2.0},
    ).json()
    assert rec["recovered"] is True and rec["rto_met"] is True and rec["rpo_met"] is True

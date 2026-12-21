"""Negative tests verifying unknown snapshots and bad recovery parameters fail cleanly."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_missing_snapshot_recovery_and_corruption_rejected(client: TestClient) -> None:
    missing = json.loads((FIXTURES / "invalid" / "missing-snapshot.json").read_text("utf-8"))
    r1 = client.post("/dr/recover", json=missing)
    assert r1.status_code == 404
    assert r1.json()["detail"]["error_code"] == "SNAPSHOT_NOT_FOUND"

    r2 = client.post("/dr/snapshots/corrupt", json={"snapshot_id": "snap-missing"})
    assert r2.status_code == 404

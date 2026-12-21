"""Failover tests confirming automatic traffic shift after consecutive failures."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_threshold_failover_shifts_traffic_to_secondary(client: TestClient) -> None:
    profiles = json.loads((FIXTURES / "failures" / "failure-profiles.json").read_text("utf-8"))
    thresh_case = profiles[1]
    last_body = {}
    for probe in thresh_case["probes"]:
        last_body = client.post("/dr/probe", json=probe).json()
    assert last_body["failover_active"] is True
    assert last_body["active_region"] == "us-west-2"

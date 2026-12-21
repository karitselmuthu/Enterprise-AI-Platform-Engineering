"""Edge-case tests verifying single transient probe failures do not flap DNS routing."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_single_failure_then_healthy_probe_resets_streak_without_failover(
    client: TestClient,
) -> None:
    p1 = client.post("/dr/probe", json={"region": "primary", "healthy": False}).json()
    assert p1["failover_active"] is False
    assert p1["active_region"] == "us-east-1"

    p2 = client.post("/dr/probe", json={"region": "primary", "healthy": True}).json()
    assert p2["failover_active"] is False
    assert p2["primary_failure_streak"] == 0

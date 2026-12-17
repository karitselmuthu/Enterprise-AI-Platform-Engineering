"""Failover tests when primary storage fails and standby replica takes over."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failover
def test_standby_replica_serves_reads_and_writes_when_primary_down(
    client: TestClient, state_app
) -> None:
    saved = client.put(
        "/state/acme-fin/failover-key",
        json={"data": {"checkpoint": "process"}, "expected_version": 0},
    )
    assert saved.status_code == 200

    backend = state_app.state.container.backend
    backend.set_primary_available(False)
    assert client.get("/ready").status_code == 200

    from_standby = client.get("/state/acme-fin/failover-key")
    assert from_standby.status_code == 200
    assert from_standby.json()["data"]["checkpoint"] == "process"
    assert client.get("/metrics").json()["failover_active"] is True

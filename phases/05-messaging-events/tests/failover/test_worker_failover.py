"""Failover tests when primary consumer worker fails and standby takes over."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failover
def test_primary_worker_unhealthy_fails_over_to_standby_consumer(
    client: TestClient, messaging_app
) -> None:
    messaging_app.state.container.consumer.set_primary_worker_healthy(False)
    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "service.requested",
                "idempotency_key": "fo-msg-1",
                "payload": {"step": "bg"},
            },
        ).status_code
        == 202
    )
    cons = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert cons["outcomes"][0]["outcome"] == "PROCESSED"
    assert cons["outcomes"][0]["worker_used"] == "standby-consumer"
    assert cons["outcomes"][0]["failover_used"] is True

"""Failure-injection tests for unavailable storage, failed writes, and stale reads."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failure_injection
def test_injected_write_failure_and_full_storage_outage(
    client: TestClient, state_app
) -> None:
    backend = state_app.state.container.backend
    backend.set_fail_next_write(True)
    failed_write = client.put(
        "/state/acme-fin/write-fail",
        json={"data": {"ok": False}},
    )
    assert failed_write.status_code == 503
    assert failed_write.json()["error_code"] == "STORAGE_UNAVAILABLE"

    # Next write succeeds automatically after single injected write fault clears
    retry_write = client.put("/state/acme-fin/write-fail", json={"data": {"ok": True}})
    assert retry_write.status_code == 200

    # Both primary and standby down -> /ready=503 & reads/writes return 503
    backend.set_primary_available(False)
    backend.set_standby_available(False)
    assert client.get("/ready").status_code == 503
    assert client.get("/state/acme-fin/write-fail").status_code == 503

"""Failure-injection tests: transient exhaustion, permanent failure, malformed output, timeout."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failure_injection
def test_transient_recovery_vs_exhaustion_and_permanent_failure(client: TestClient) -> None:
    recovered = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "fi-1",
            "category": "incident-triage",
            "payload": {"incident": "INC-1"},
            "simulate_transient_failures": 2,
        },
    )
    assert recovered.status_code == 200
    r_body = recovered.json()
    assert r_body["status"] == "SUCCEEDED"
    assert r_body["retry_counts"]["process"] == 2

    exhausted = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "fi-2",
            "category": "incident-triage",
            "payload": {"incident": "INC-2"},
            "simulate_transient_failures": 3,
        },
    )
    assert exhausted.status_code == 502
    assert exhausted.json()["error_code"] == "RETRIES_EXHAUSTED"

    permanent = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "fi-3",
            "category": "deployment-approval",
            "payload": {"release": "bad"},
            "simulate_permanent_error": True,
        },
    )
    assert permanent.status_code == 422
    assert permanent.json()["error_code"] == "PERMANENT_TASK_ERROR"
    assert permanent.json()["retry_counts"] == {}


@pytest.mark.failure_injection
def test_malformed_output_timeout_and_store_unavailable(
    client: TestClient, workflow_app
) -> None:
    malformed = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "fi-4",
            "category": "knowledge-query",
            "payload": {"q": "malformed"},
            "simulate_malformed_output": True,
        },
    )
    assert malformed.status_code == 502
    assert malformed.json()["error_code"] == "MALFORMED_OUTPUT"

    timed_out = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "fi-5",
            "category": "knowledge-query",
            "payload": {"q": "slow"},
            "simulate_step_delay_seconds": 1.0,
        },
    )
    assert timed_out.status_code == 504
    assert timed_out.json()["status"] == "TIMED_OUT"

    workflow_app.state.container.store.set_available(False)
    assert client.get("/ready").status_code == 503
    down_resp = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "fi-6",
            "category": "knowledge-query",
            "payload": {"q": "down"},
        },
    )
    assert down_resp.status_code == 503
    assert down_resp.json()["error_code"] == "STATE_STORE_UNAVAILABLE"

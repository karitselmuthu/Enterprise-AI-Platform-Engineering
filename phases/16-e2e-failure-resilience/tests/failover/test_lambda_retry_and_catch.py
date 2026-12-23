"""Failover tests validating Step Functions Retry/Catch and Lambda state transitions."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failover
def test_retry_up_to_limit_recovers_and_over_limit_fails_explicitly(
    resilience_client: TestClient,
) -> None:
    baseline = json.loads((FIXTURES / "valid" / "baseline-candidate.json").read_text("utf-8"))

    # fail_attempts=2 succeeds on attempt 3 (within MaxAttempts=2 retries)
    ok_resp = resilience_client.post(
        "/resilience/execute",
        json={
            **baseline,
            "idempotency_key": "idem-failover-max-2",
            "fault_scenario": "transient_task_error",
            "fault_config": {
                "scenario": "transient_task_error",
                "fail_attempts": 2,
                "fault_source": "test-config",
            },
        },
    ).json()
    assert ok_resp["state"] == "COMPLETED"
    assert ok_resp["attempts"] == 3
    assert ok_resp["recovered_via_retry"] is True

    # fail_attempts=3 exceeds MaxAttempts=2 retries -> explicit FAILED
    fail_resp = resilience_client.post(
        "/resilience/execute",
        json={
            **baseline,
            "idempotency_key": "idem-failover-exceed-3",
            "fault_scenario": "transient_task_error",
            "fault_config": {
                "scenario": "transient_task_error",
                "fail_attempts": 3,
                "fault_source": "test-config",
            },
        },
    ).json()
    assert fail_resp["state"] == "FAILED"
    assert fail_resp["reason_code"] == "RETRIES_EXHAUSTED"
    assert fail_resp["attempts"] == 3

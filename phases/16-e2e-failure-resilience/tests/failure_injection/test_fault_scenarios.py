"""Failure injection tests covering all six Phase 16 controlled fault scenarios."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failure_injection
def test_all_controlled_fault_scenarios_behave_as_designed(resilience_client: TestClient) -> None:
    faults = json.loads((FIXTURES / "synthetic" / "fault-scenarios.json").read_text("utf-8"))
    denied = json.loads((FIXTURES / "invalid" / "denied-access.json").read_text("utf-8"))

    # 1. Transient task error -> bounded retry recovers -> COMPLETED
    t = resilience_client.post("/resilience/execute", json=faults["transient_task_error"]).json()
    assert t["state"] == "COMPLETED"
    assert t["attempts"] == 2
    assert t["recovered_via_retry"] is True
    assert t["artifact_written"] is True

    # 2. Exhausted retries -> stops cleanly at 1 + max_retries (3) -> FAILED
    e = resilience_client.post("/resilience/execute", json=faults["exhausted_retries"]).json()
    assert e["state"] == "FAILED"
    assert e["reason_code"] == "RETRIES_EXHAUSTED"
    assert e["attempts"] == 3
    assert e["artifact_written"] is False
    assert e["compensation_executed"] is True

    # 3. Interrupted execution -> saves checkpoint in INTERRUPTED state
    i = resilience_client.post("/resilience/execute", json=faults["interrupted_execution"]).json()
    assert i["state"] == "INTERRUPTED"
    assert i["reason_code"] == "EXECUTION_INTERRUPTED"
    assert i["checkpoint"]["task_completed"] is True
    assert i["artifact_written"] is False

    # 4. Artifact storage failure -> Catch sets compensation_executed=True -> FAILED
    s = resilience_client.post(
        "/resilience/execute", json=faults["artifact_storage_failure"]
    ).json()
    assert s["state"] == "FAILED"
    assert s["reason_code"] == "ARTIFACT_STORAGE_FAILURE"
    assert s["compensation_executed"] is True
    assert s["artifact_written"] is False

    # 5. Denied access -> zero retries -> FAILED ACCESS_DENIED
    d = resilience_client.post("/resilience/execute", json=denied).json()
    assert d["state"] == "FAILED"
    assert d["reason_code"] == "ACCESS_DENIED"
    assert d["attempts"] == 1
    assert d["artifact_written"] is False

    # 6. DynamoDB adapter outage returns 503 DYNAMODB_UNAVAILABLE cleanly
    resilience_client.post(
        "/resilience/faults/toggle",
        json={"target": "dynamodb", "fault_active": True, "source": "test-config"},
    )
    ddb_down = resilience_client.post(
        "/resilience/execute",
        json={**faults["transient_task_error"], "idempotency_key": "idem-ddb-down"},
    )
    assert ddb_down.status_code == 503
    assert ddb_down.json()["detail"]["error_code"] == "DYNAMODB_UNAVAILABLE"
    resilience_client.post(
        "/resilience/faults/toggle",
        json={"target": "dynamodb", "fault_active": False, "source": "test-config"},
    )

"""Negative tests verifying test-config fault gate and idempotency payload conflict rejection."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_fault_injection_blocked_unless_enabled_by_test_config(
    strict_resilience_client: TestClient,
) -> None:
    faults = json.loads((FIXTURES / "synthetic" / "fault-scenarios.json").read_text("utf-8"))
    resp = strict_resilience_client.post("/resilience/execute", json=faults["transient_task_error"])
    assert resp.status_code == 403
    assert resp.json()["detail"]["error_code"] == "FAULT_INJECTION_DISABLED"

    toggle = strict_resilience_client.post(
        "/resilience/faults/toggle",
        json={"target": "s3", "fault_active": True, "source": "test-config"},
    )
    assert toggle.status_code == 403


@pytest.mark.negative
def test_idempotency_conflict_and_unknown_execution_rejected(resilience_client: TestClient) -> None:
    baseline = json.loads((FIXTURES / "valid" / "baseline-candidate.json").read_text("utf-8"))
    first = resilience_client.post("/resilience/execute", json=baseline)
    assert first.status_code == 200

    # Same idempotency_key with changed prompt_version conflicts -> 409
    altered = {**baseline, "prompt_version": "prompt-v9.9-tampered"}
    conflict = resilience_client.post("/resilience/execute", json=altered)
    assert conflict.status_code == 409
    assert conflict.json()["detail"]["error_code"] == "IDEMPOTENCY_CONFLICT"

    missing = resilience_client.get("/resilience/executions/exec-does-not-exist")
    assert missing.status_code == 404
    assert missing.json()["detail"]["error_code"] == "EXECUTION_NOT_FOUND"

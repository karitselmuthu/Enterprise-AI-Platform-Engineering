"""Failure injection tests for QA eval regression, model outage, and policy outage."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failure_injection
def test_qa_eval_regression_and_layer_outages_block_safely(sdlc_client: TestClient) -> None:
    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))

    # 1. QA evaluation score regression blocks release cleanly
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "eval", "fault_active": True})
    regressed = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "correlation_id": "corr-gate-f-eval-fail"},
    ).json()
    assert regressed["status"] == "BLOCKED"
    assert regressed["reason_code"] == "QA_EVAL_REGRESSION_BLOCKED"
    assert regressed["release_status"] == "BLOCKED"
    assert regressed["eval_passed"] is False
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "eval", "fault_active": False})

    # 2. Total Phase 08 model outage aborts cleanly
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "08", "fault_active": True})
    mod_out = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "correlation_id": "corr-gate-f-p08-out"},
    ).json()
    assert mod_out["status"] == "FAILED"
    assert mod_out["reason_code"] == "PROVIDER_UNAVAILABLE"
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "08", "fault_active": False})

    # 3. Phase 10 policy engine outage fails closed at triage
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "10", "fault_active": True})
    pol_out = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "correlation_id": "corr-gate-f-p10-out"},
    ).json()
    assert pol_out["status"] == "FAILED"
    assert pol_out["reason_code"] == "POLICY_ENGINE_UNAVAILABLE"

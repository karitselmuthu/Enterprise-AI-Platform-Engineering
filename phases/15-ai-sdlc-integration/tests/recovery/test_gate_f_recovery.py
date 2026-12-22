"""Recovery tests verifying clean Gate F restoration after multi-layer faults."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.recovery
def test_gate_f_recovers_eval_models_and_primary_region(sdlc_client: TestClient) -> None:
    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))

    for target in ("eval", "08", "12"):
        sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": target, "fault_active": True})

    for target in ("eval", "08", "12"):
        sdlc_client.post(
            "/sdlc/faults/toggle", json={"target_phase": target, "fault_active": False}
        )

    status = sdlc_client.get("/sdlc/status").json()
    assert status["status"] == "ready"
    assert status["eval_regression_forced"] is False

    res = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "correlation_id": "corr-gate-f-recovered"},
    ).json()
    assert res["status"] == "COMPLETED"
    assert res["dr_region"] == "us-east-1"
    assert res["eval_passed"] is True
    assert res["release_status"] == "PROMOTED"

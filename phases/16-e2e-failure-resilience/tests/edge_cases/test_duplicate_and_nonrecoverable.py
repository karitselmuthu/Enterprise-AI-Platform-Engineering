"""Edge case tests: idempotent duplicate replay and non-recoverable resume guard."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.edge_case
def test_duplicate_request_prevents_repeated_side_effects(resilience_client: TestClient) -> None:
    baseline = json.loads((FIXTURES / "valid" / "baseline-candidate.json").read_text("utf-8"))

    first = resilience_client.post("/resilience/execute", json=baseline).json()
    second = resilience_client.post("/resilience/execute", json=baseline).json()

    assert second["execution_id"] == first["execution_id"]
    assert second["idempotent_replay"] is True
    assert second["side_effect_count"] == 1
    assert second["s3_uri"] == first["s3_uri"]

    # Confirm only 1 artifact stored and zero extra executions created
    status = resilience_client.get("/resilience/status").json()
    assert status["total_executions"] == 1
    assert status["total_artifacts"] == 1


@pytest.mark.edge_case
def test_cannot_resume_already_completed_or_exhausted_execution(
    resilience_client: TestClient,
) -> None:
    baseline = json.loads((FIXTURES / "valid" / "baseline-candidate.json").read_text("utf-8"))
    completed = resilience_client.post("/resilience/execute", json=baseline).json()

    res = resilience_client.post(
        f"/resilience/executions/{completed['execution_id']}/resume",
        json={"clear_faults": True, "reason": "Test invalid resume"},
    )
    assert res.status_code == 409
    assert res.json()["detail"]["error_code"] == "NON_RECOVERABLE_STATE"

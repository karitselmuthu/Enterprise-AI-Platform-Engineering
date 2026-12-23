"""Integration tests for Phase 16 normal API Gateway -> Lambda -> Step Functions flow."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_baseline_e2e_workflow_records_state_artifact_and_logs(
    resilience_client: TestClient,
) -> None:
    assert resilience_client.get("/health").status_code == 200
    ready = resilience_client.get("/ready").json()
    assert ready["status"] == "ready"
    assert ready["asl_states"] >= 9

    scenarios = resilience_client.get("/resilience/scenarios").json()
    assert len(scenarios) == 6

    baseline = json.loads((FIXTURES / "valid" / "baseline-candidate.json").read_text("utf-8"))
    resp = resilience_client.post("/resilience/execute", json=baseline)
    assert resp.status_code == 200
    data = resp.json()

    assert data["state"] == "COMPLETED"
    assert data["attempts"] == 1
    assert data["side_effect_count"] == 1
    assert data["artifact_written"] is True
    assert data["s3_uri"].startswith("s3://eaipe-phase16-resilience-artifacts/phase16/")
    assert len(data["artifact_sha256"]) == 64
    assert resp.headers["X-Correlation-ID"] == data["correlation_id"]

    fetched = resilience_client.get(f"/resilience/executions/{data['execution_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["state"] == "COMPLETED"

    status = resilience_client.get("/resilience/status").json()
    assert status["total_executions"] == 1
    assert status["total_artifacts"] == 1
    assert len(status["recent_logs"]) >= 1

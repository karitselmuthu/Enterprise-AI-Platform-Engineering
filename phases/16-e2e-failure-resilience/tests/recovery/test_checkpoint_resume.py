"""Recovery tests verifying checkpoint resume after interruption & S3 storage failure."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.recovery
def test_resume_interrupted_and_storage_failed_runs_without_duplicate_task(
    resilience_client: TestClient,
) -> None:
    faults = json.loads((FIXTURES / "synthetic" / "fault-scenarios.json").read_text("utf-8"))

    # 1. Interrupted run -> checkpoint -> resume -> COMPLETED without re-running task
    interrupted = resilience_client.post(
        "/resilience/execute", json=faults["interrupted_execution"]
    ).json()
    assert interrupted["state"] == "INTERRUPTED"
    assert interrupted["side_effect_count"] == 1

    resumed_int = resilience_client.post(
        f"/resilience/executions/{interrupted['execution_id']}/resume",
        json={"clear_faults": True, "reason": "Recover after process restart"},
    ).json()
    assert resumed_int["state"] == "COMPLETED"
    assert resumed_int["resumed_from_checkpoint"] is True
    assert resumed_int["side_effect_count"] == 1
    assert resumed_int["artifact_written"] is True

    # 2. Storage failure -> Catch & compensation -> resume after S3 recovers -> COMPLETED
    storage_failed = resilience_client.post(
        "/resilience/execute", json=faults["artifact_storage_failure"]
    ).json()
    assert storage_failed["state"] == "FAILED"
    assert storage_failed["compensation_executed"] is True

    resumed_s3 = resilience_client.post(
        f"/resilience/executions/{storage_failed['execution_id']}/resume",
        json={"clear_faults": True, "reason": "S3 availability restored"},
    ).json()
    assert resumed_s3["state"] == "COMPLETED"
    assert resumed_s3["resumed_from_checkpoint"] is True
    assert resumed_s3["side_effect_count"] == 1
    assert resumed_s3["artifact_written"] is True

"""Security & operational logging tests for IAM/S3 access denial and trace run IDs."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.security
def test_iam_access_denied_blocks_pipeline_and_logs_run_id_and_reason(
    sdlc_client: TestClient,
) -> None:
    cand = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))

    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "iam", "fault_active": True})
    denied = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-iam-denied",
            "idempotency_key": "idem-iam-denied",
            "correlation_id": "corr-iam-denied-001",
        },
    ).json()
    assert denied["state"] == "failed"
    assert denied["reason_code"] == "ACCESS_DENIED"
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "iam", "fault_active": False})

    events = sdlc_client.app.state.container.pipeline.adapter.log_events
    matched = [
        ev
        for ev in events
        if ev["run_id"] == denied["run_id"] and ev["reason_code"] == "ACCESS_DENIED"
    ]
    assert len(matched) == 1
    assert matched[0]["correlation_id"] == "corr-iam-denied-001"
    assert matched[0]["candidate_id"] == "cand-iam-denied"

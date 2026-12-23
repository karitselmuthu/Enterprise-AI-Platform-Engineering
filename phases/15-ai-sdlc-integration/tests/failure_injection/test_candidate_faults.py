"""Failure injection tests: build timeout, S3 unavailable, promotion fail, rollback fail."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failure_injection
def test_build_timeout_storage_unavailable_and_rollback_failure(sdlc_client: TestClient) -> None:
    cand = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))

    # 1. Build timeout
    to_res = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-timeout",
            "idempotency_key": "idem-timeout",
            "simulate_build_timeout": True,
        },
    ).json()
    assert to_res["state"] == "failed"
    assert to_res["build_status"] == "TIMED_OUT"
    assert to_res["reason_code"] == "BUILD_TIMEOUT"

    # 2. Storage unavailable via adapter toggle and request flag
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "s3", "fault_active": True})
    s3_res = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={**cand, "candidate_id": "cand-s3-down", "idempotency_key": "idem-s3-down"},
    ).json()
    assert s3_res["state"] == "failed"
    assert s3_res["reason_code"] == "STORAGE_UNAVAILABLE"
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "s3", "fault_active": False})

    # 3. Rollback failure returns 422 ROLLBACK_FAILED
    rb_fail = sdlc_client.post(
        "/sdlc/candidates/rollback",
        json={"reason": "Test failure", "simulate_rollback_failure": True},
    )
    assert rb_fail.status_code == 422
    assert rb_fail.json()["detail"]["error_code"] == "ROLLBACK_FAILED"

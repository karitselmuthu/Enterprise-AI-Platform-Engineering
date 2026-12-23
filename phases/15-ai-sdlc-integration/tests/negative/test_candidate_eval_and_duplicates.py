"""Negative tests for failing/malformed evaluation, premature promote, and duplicate requests."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_failing_evaluation_blocks_promotion_and_rejects_duplicate(sdlc_client: TestClient) -> None:
    cand = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))
    invalid = json.loads((FIXTURES / "invalid" / "eval-cases.json").read_text(encoding="utf-8"))

    # 1. Failing threshold blocks promotion
    bad_cand = {
        **cand,
        "candidate_id": "cand-bad-eval",
        "idempotency_key": "idem-bad-eval",
        "evaluation_metrics": invalid["below_threshold"],
        "auto_promote": True,
    }
    res = sdlc_client.post("/sdlc/candidates/submit", json=bad_cand).json()
    assert res["state"] == "rejected"
    assert res["promotion_decision"] == "BLOCKED"
    assert res["reason_code"] == "EVAL_THRESHOLD_FAILED"

    # Explicit promote of rejected candidate must return 409 CONFLICT
    promo = sdlc_client.post("/sdlc/candidates/promote", json={"candidate_id": "cand-bad-eval"})
    assert promo.status_code == 409
    assert promo.json()["detail"]["error_code"] == "INVALID_STATE_TRANSITION"

    # 2. Missing metric & malformed eval blocked
    missing_res = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-missing-eval",
            "idempotency_key": "idem-missing-eval",
            "evaluation_metrics": invalid["missing_metric"],
        },
    ).json()
    assert missing_res["state"] == "rejected"
    assert "EVAL_MISSING_METRIC" in missing_res["reason_code"]

    # 3. Duplicate submission returns 409 CONFLICT
    dup = sdlc_client.post("/sdlc/candidates/submit", json=bad_cand)
    assert dup.status_code == 409
    assert dup.json()["detail"]["error_code"] == "DUPLICATE_CANDIDATE"

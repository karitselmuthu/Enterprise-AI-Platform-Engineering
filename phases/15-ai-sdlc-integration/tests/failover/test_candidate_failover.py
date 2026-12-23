"""Failover tests verifying failed promotion auto-rolls back to previous known-good version."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failover
def test_failed_promotion_automatically_reverts_to_known_good_version(
    sdlc_client: TestClient,
) -> None:
    cand = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))

    res = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-failover-1",
            "idempotency_key": "idem-failover-1",
            "auto_promote": True,
            "simulate_promotion_failure": True,
        },
    ).json()
    assert res["state"] == "rolled_back"
    assert res["promotion_decision"] == "ROLLED_BACK"
    assert res["active_version"] == "cand-baseline-v1.0.0"
    assert res["reason_code"] == "PROMOTION_FAILED_ROLLED_BACK"

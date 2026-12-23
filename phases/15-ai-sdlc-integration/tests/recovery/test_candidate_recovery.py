"""Recovery tests restoring previous known-good candidate versions across promotions."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.recovery
def test_promote_good_version_then_recover_from_subsequent_promotion_failure(
    sdlc_client: TestClient,
) -> None:
    cand = json.loads((FIXTURES / "synthetic" / "candidate.json").read_text(encoding="utf-8"))

    # 1. Promote candidate v1.5 cleanly
    v15 = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-v1-5-good",
            "idempotency_key": "idem-v1-5-good",
            "auto_promote": True,
        },
    ).json()
    assert v15["state"] == "promoted"
    assert v15["active_version"] == "cand-v1-5-good@prompt-v1.5"

    # 2. Failed promotion on v1.6 restores v1.5 cleanly
    v16 = sdlc_client.post(
        "/sdlc/candidates/submit",
        json={
            **cand,
            "candidate_id": "cand-v1-6-bad",
            "prompt_version": "prompt-v1.6",
            "idempotency_key": "idem-v1-6-bad",
            "auto_promote": True,
            "simulate_promotion_failure": True,
        },
    ).json()
    assert v16["state"] == "rolled_back"
    assert v16["active_version"] == "cand-v1-5-good@prompt-v1.5"

    # 3. Manual operator rollback restores baseline v1.0.0
    rb = sdlc_client.post(
        "/sdlc/candidates/rollback",
        json={"reason": "Manual recovery to baseline"},
    ).json()
    assert rb["decision"] == "ROLLED_BACK"
    assert rb["active_version"] == "cand-baseline-v1.0.0"

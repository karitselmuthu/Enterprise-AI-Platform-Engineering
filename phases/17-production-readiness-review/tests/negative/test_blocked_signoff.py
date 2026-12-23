"""Negative tests enforcing BLOCKED verdicts and signoff rejection."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_production_without_dr_and_open_findings_blocks_signoff(prr_client: TestClient) -> None:
    prod_req = json.loads((FIXTURES / "invalid" / "prr-blocked-prod.json").read_text("utf-8"))
    rep = prr_client.post("/prr/evaluate", json=prod_req).json()
    assert rep["verdict"] == "BLOCKED"
    assert len(rep["blocking_reasons"]) >= 1

    sign_fail = prr_client.post(
        "/prr/signoff",
        json={"review_id": rep["review_id"], "approver": "lead", "caller_role": "prr-approver"},
    )
    assert sign_fail.status_code == 409
    assert sign_fail.json()["detail"]["error_code"] == "SIGNOFF_BLOCKED"

    # Uncleaned sandbox or Open Critical findings also block
    cases = json.loads((FIXTURES / "synthetic" / "prr-eval-cases.json").read_text("utf-8"))
    for key in ("uncleaned_sandbox", "security_finding_open", "over_budget"):
        blocked = prr_client.post("/prr/evaluate", json=cases[key]).json()
        assert blocked["verdict"] == "BLOCKED"

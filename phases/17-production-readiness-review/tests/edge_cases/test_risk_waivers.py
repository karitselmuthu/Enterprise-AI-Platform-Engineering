"""Edge case tests: critical risk waiver guard and APPROVED when all risks mitigated."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.edge_case
def test_waiving_nonblocking_vs_blocking_risks_transitions_to_approved(
    prr_client: TestClient,
) -> None:
    # Cannot waive production-blocking PRR-01 without explicit critical override
    blocked_waive = prr_client.post(
        "/prr/risks/PRR-01/waive",
        json={"approver": "sec-lead", "reason": "Try bypass", "allow_critical_override": False},
    )
    assert blocked_waive.status_code == 409
    assert blocked_waive.json()["detail"]["error_code"] == "RISK_WAIVER_BLOCKED"

    # Waive non-blocking PRR-02, PRR-03, and explicitly override PRR-01 for drill verification
    for rid, override in [("PRR-02", False), ("PRR-03", False), ("PRR-01", True)]:
        res = prr_client.post(
            f"/prr/risks/{rid}/waive",
            json={
                "approver": "cab-board",
                "reason": "Controlled sandbox review waiver",
                "allow_critical_override": override,
            },
        )
        assert res.status_code == 200
        assert res.json()["status"] == "WAIVED"

    req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    report = prr_client.post("/prr/evaluate", json=req).json()
    assert report["verdict"] == "APPROVED"

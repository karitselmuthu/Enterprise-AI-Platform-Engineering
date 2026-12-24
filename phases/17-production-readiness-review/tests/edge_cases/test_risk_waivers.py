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

    # Production with require_multi_region_dr=True is blocked while PRR-01/PRR-05 are open,
    # without citing outdated Ollama text
    prod_req = {
        "release_tag": "v1.0.0-prod",
        "target_environment": "production",
        "monthly_budget_usd": 15.0,
        "confirm_sandbox_cleanup": True,
        "require_multi_region_dr": True,
    }
    blocked_prod = prr_client.post("/prr/evaluate", json=prod_req).json()
    assert blocked_prod["verdict"] == "BLOCKED"
    assert "ollama" not in " ".join(blocked_prod["blocking_reasons"]).lower()

    # Waive all remaining open risks (blocking risks require explicit critical override)
    for risk in prr_client.get("/prr/risks").json():
        if risk["status"] not in {"OPEN", "DEFERRED"}:
            continue
        res = prr_client.post(
            f"/prr/risks/{risk['risk_id']}/waive",
            json={
                "approver": "cab-board",
                "reason": "Controlled sandbox and production waiver",
                "allow_critical_override": bool(risk["blocks_production"]),
            },
        )
        assert res.status_code == 200
        assert res.json()["status"] == "WAIVED"

    req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    report = prr_client.post("/prr/evaluate", json=req).json()
    assert report["verdict"] == "APPROVED"

    # Once every risk is closed, production with require_multi_region_dr=True approves cleanly
    prod_approved = prr_client.post("/prr/evaluate", json=prod_req).json()
    assert prod_approved["verdict"] == "APPROVED"
    assert prod_approved["blocking_reasons"] == []

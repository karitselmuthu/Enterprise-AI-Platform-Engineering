"""Unit tests for Phase 17 PRR engine & adapter."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.unit
def test_inventory_and_default_risks_cover_phases_01_to_16(prr_client: TestClient) -> None:
    inv = prr_client.get("/prr/inventory").json()
    assert inv["phases_checked"] == 16
    assert inv["complete_assessments"] == 16
    assert inv["local_testing_guides"] == 16
    assert inv["dockerfiles_present"] == 16
    assert inv["runbooks_present"] == 16

    risks = prr_client.get("/prr/risks").json()
    ids = {r["risk_id"] for r in risks}
    assert {"PRR-01", "PRR-02", "PRR-03", "PRR-04", "PRR-05"}.issubset(ids)
    by_id = {r["risk_id"]: r for r in risks}
    assert by_id["PRR-04"]["status"] == "MITIGATED"
    assert by_id["PRR-05"]["status"] == "OPEN"

    sandbox_req = json.loads((FIXTURES / "valid" / "prr-sandbox.json").read_text("utf-8"))
    report = prr_client.post("/prr/evaluate", json=sandbox_req).json()
    assert report["verdict"] == "CONDITIONAL_APPROVAL"
    assert report["overall_score"] >= 95.0

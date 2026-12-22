"""Failover tests verifying Gate F pipeline continuity during DR & telemetry outages."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.failover
def test_gate_f_continues_on_secondary_dr_region_and_exporter_outage(
    sdlc_client: TestClient,
) -> None:
    payload = json.loads((FIXTURES / "valid" / "execute-pipeline.json").read_text(encoding="utf-8"))

    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "11", "fault_active": True})
    sdlc_client.post("/sdlc/faults/toggle", json={"target_phase": "12", "fault_active": True})

    res = sdlc_client.post(
        "/sdlc/pipeline/execute",
        json={**payload, "correlation_id": "corr-gate-f-failover"},
    ).json()
    assert res["status"] == "COMPLETED"
    assert res["dr_region"] == "us-west-2"

    status = sdlc_client.get("/sdlc/status").json()
    assert status["status"] == "degraded"
    assert status["dr_status"]["active_region"] == "us-west-2"

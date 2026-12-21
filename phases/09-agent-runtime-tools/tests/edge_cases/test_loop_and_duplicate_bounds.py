"""Edge-case tests for duplicate-call loop breaking and max_steps / max_tool_calls bounds."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.edge_case
def test_duplicate_tool_call_circuit_breaker_stops_stuck_loop(client: TestClient) -> None:
    faults = json.loads((FIXTURES_DIR / "synthetic" / "tools.json").read_text(encoding="utf-8"))[
        "scripted_faults"
    ]
    res = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Repeated identical lookup",
            "planned_steps": faults["duplicate_loop"],
        },
    ).json()
    assert res["status"] == "STOPPED_LOOP_LIMIT"
    assert res["error_code"] == "DUPLICATE_TOOL_CALL_LIMIT"
    assert res["tool_calls_executed"] == 2


@pytest.mark.edge_case
def test_max_steps_stops_run_without_exceeding_cap(client: TestClient) -> None:
    res = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Check ticket INC-1042 and compute SLA credit.",
            "max_steps": 2,
        },
    ).json()
    assert res["status"] == "STOPPED_LOOP_LIMIT"
    assert res["error_code"] == "MAX_STEPS_EXCEEDED"
    assert res["steps_executed"] == 2

"""Recovery tests verifying resume after interruption & planner restoration."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_resume_continues_interrupted_run_without_duplicating_step_zero(
    client: TestClient,
) -> None:
    interrupted = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Check ticket INC-1042 and compute SLA credit.",
            "interrupt_after_step": 1,
        },
    ).json()
    assert interrupted["status"] == "INTERRUPTED"
    assert interrupted["steps_executed"] == 1
    assert interrupted["tool_calls_executed"] == 1

    resumed = client.post(
        f"/agent/runs/{interrupted['run_id']}/resume",
        json={"clear_faults": True},
    ).json()
    assert resumed["status"] == "COMPLETED"
    assert resumed["tool_calls_executed"] == 2
    assert resumed["steps_executed"] == 3
    assert [t["tool_name"] for t in resumed["trace"]] == [
        "lookup_ticket",
        "calculate_sla_credit",
        None,
    ]

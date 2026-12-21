"""Security tests verifying consequential tools cannot execute unapproved."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.security
def test_high_risk_tool_blocked_without_explicit_approval_even_via_scripted_plan(
    client: TestClient,
) -> None:
    res = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Bypass approval attempt",
            "planned_steps": [
                {
                    "action_type": "CALL_TOOL",
                    "tool_name": "scale_service_replicas",
                    "args": {"service_name": "inference-api", "replicas": 9},
                }
            ],
        },
    ).json()
    assert res["status"] == "AWAITING_APPROVAL"
    assert res["tool_calls_executed"] == 0
    assert res["pending_action"]["tool_name"] == "scale_service_replicas"

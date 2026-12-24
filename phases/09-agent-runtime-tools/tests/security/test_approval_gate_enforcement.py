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


@pytest.mark.security
def test_agent_cannot_use_a_tool_outside_the_callers_role(client: TestClient) -> None:
    body = {
        "tenant_id": "acme-fin",
        "goal": "Scale the inference API to 5 replicas.",
        "allowed_tools": ["lookup_ticket"],
    }
    denied = client.post("/agent/runs", json=body).json()
    assert denied["status"] == "FAILED" and denied["error_code"] == "TOOL_NOT_PERMITTED"
    assert denied["pending_action"] is None and denied["tool_calls_executed"] == 0

    body["allowed_tools"] = ["scale_service_replicas"]
    assert client.post("/agent/runs", json=body).json()["status"] == "AWAITING_APPROVAL"

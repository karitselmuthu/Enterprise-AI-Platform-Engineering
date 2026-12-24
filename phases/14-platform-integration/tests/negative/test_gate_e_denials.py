"""Negative Gate E tests verifying ingress/RBAC blocks stop execution cleanly."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def test_unauthorized_jwt_and_disallowed_tool_short_circuit_safely(client: TestClient) -> None:
    cases = json.loads((FIXTURES / "invalid" / "denied-flows.json").read_text("utf-8"))
    for case in cases:
        resp = client.post("/platform/execute", json=case["payload"]).json()
        assert resp["status"] == "DENIED"
        assert resp["reason_code"] == case["expected_reason"]
        assert "09" not in resp["layers_executed"]
        assert "13" not in resp["layers_executed"]

    status = client.get("/platform/status").json()
    assert status["finops_summary"]["total_platform_spend_usd"] == 0.0
    obs_client = client.app.state.container.runtime.clients["11"]
    traces = obs_client.get("/telemetry/traces").json()["traces"]
    requests = [t for t in traces if t["operation"] == "platform.execute"]
    assert [t["status"] for t in requests] == ["DENIED"] * len(cases)


def test_agent_chosen_tool_is_checked_against_the_role(client: TestClient) -> None:
    body = {"goal": "Scale the inference API to 5 replicas.", "tool_name": "lookup_ticket"}
    resp = client.post("/platform/execute", json={**body, "role": "analyst"}).json()
    assert (resp["status"], resp["reason_code"]) == ("DENIED", "TOOL_NOT_PERMITTED")
    assert resp["sanitized_output"] == ""

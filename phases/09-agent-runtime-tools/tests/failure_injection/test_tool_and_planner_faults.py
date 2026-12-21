"""Failure-injection tests for tool timeout, malformed output, and planner outage."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.failure_injection
def test_tool_timeout_and_malformed_output_retry_then_fail(client: TestClient) -> None:
    timeout_res = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Lookup ticket INC-1042 status.",
            "simulate_tool_timeout": True,
        },
    ).json()
    assert timeout_res["status"] == "FAILED"
    assert timeout_res["error_code"] == "TOOL_TIMEOUT"
    assert timeout_res["trace"][0]["observation"]["attempts"] == 2

    malformed_res = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Lookup ticket INC-1042 status.",
            "simulate_malformed_tool_output": True,
        },
    ).json()
    assert malformed_res["status"] == "FAILED"
    assert malformed_res["error_code"] == "MALFORMED_TOOL_OUTPUT"


@pytest.mark.failure_injection
def test_planner_outage_marks_unready_and_returns_503(client: TestClient) -> None:
    assert client.post("/planner/toggle", json={"available": False}).status_code == 200
    assert client.get("/ready").status_code == 503

    res = client.post(
        "/agent/runs",
        json={"tenant_id": "acme-fin", "goal": "Lookup ticket INC-1042 status."},
    )
    assert res.status_code == 503
    assert res.json()["error_code"] == "MODEL_UNAVAILABLE"

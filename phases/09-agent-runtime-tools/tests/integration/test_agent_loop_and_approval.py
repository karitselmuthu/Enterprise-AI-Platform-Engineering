"""Integration tests for zero/single/multi-tool runs and human approval flow."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.integration
def test_valid_task_patterns_and_approval_pause(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"
    assert len(client.get("/tools").json()) == 3

    lines = (FIXTURES_DIR / "valid" / "tasks.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        case = json.loads(line)
        res = client.post(
            "/agent/runs",
            json={"tenant_id": case["tenant_id"], "goal": case["goal"]},
        )
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["status"] == case["expected_status"]
        assert body["tool_calls_executed"] == case["expected_tools"]


@pytest.mark.integration
def test_approval_decision_executes_or_rejects_consequential_action(client: TestClient) -> None:
    paused_a = client.post(
        "/agent/runs",
        json={"tenant_id": "acme-fin", "goal": "Scale service inference-api to 5 replicas"},
    ).json()
    assert paused_a["status"] == "AWAITING_APPROVAL"
    assert paused_a["pending_action"]["tool_name"] == "scale_service_replicas"

    approved = client.post(
        f"/agent/runs/{paused_a['run_id']}/approve",
        json={"approved": True, "reviewer_id": "sre-lead"},
    ).json()
    assert approved["status"] == "COMPLETED"
    assert approved["tool_calls_executed"] == 1
    assert approved["trace"][0]["observation"]["applied"] is True

    paused_b = client.post(
        "/agent/runs",
        json={"tenant_id": "acme-fin", "goal": "Scale service gateway-api to 8 replicas"},
    ).json()
    rejected = client.post(
        f"/agent/runs/{paused_b['run_id']}/approve",
        json={"approved": False, "reviewer_id": "sre-lead", "reason": "Change freeze"},
    ).json()
    assert rejected["status"] == "REJECTED"
    assert rejected["tool_calls_executed"] == 0

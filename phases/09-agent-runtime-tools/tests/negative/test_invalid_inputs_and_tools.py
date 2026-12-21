"""Negative tests for invalid configs, bad inputs, unknown tools, and bad tool args."""

import json
from pathlib import Path

import pytest
from config.settings import AgentConfigError, load_agent_settings
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_invalid_agent_configs_fail_fast() -> None:
    data = json.loads((FIXTURES_DIR / "invalid" / "configs.json").read_text(encoding="utf-8"))
    for case in data["invalid_overrides"]:
        with pytest.raises(AgentConfigError):
            load_agent_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_invalid_run_payloads_return_422(client: TestClient) -> None:
    lines = (FIXTURES_DIR / "invalid" / "tasks.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        res = client.post("/agent/runs", json=json.loads(line))
        assert res.status_code == 422, res.text


@pytest.mark.negative
def test_unknown_tool_and_bad_args_fail_cleanly(client: TestClient) -> None:
    faults = json.loads((FIXTURES_DIR / "synthetic" / "tools.json").read_text(encoding="utf-8"))[
        "scripted_faults"
    ]
    res_unknown = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Run unknown tool",
            "planned_steps": faults["unknown_tool"],
        },
    ).json()
    assert res_unknown["status"] == "FAILED"
    assert res_unknown["error_code"] == "UNKNOWN_TOOL"

    res_args = client.post(
        "/agent/runs",
        json={
            "tenant_id": "acme-fin",
            "goal": "Call ticket with bad id",
            "planned_steps": faults["invalid_args"],
        },
    ).json()
    assert res_args["status"] == "FAILED"
    assert res_args["error_code"] == "INVALID_TOOL_ARGS"

"""Negative tests for invalid configs, invalid payloads, and invalid transitions."""

import pytest
from config.settings import WorkflowConfigError, load_workflow_settings
from fastapi.testclient import TestClient


@pytest.mark.negative
def test_invalid_configs_fail_fast(fixtures_dir, load_json) -> None:
    for case in load_json(fixtures_dir / "invalid" / "configs.json"):
        with pytest.raises(WorkflowConfigError):
            load_workflow_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_invalid_payloads_rejected_and_empty_payload_fails_validate(
    client: TestClient, fixtures_dir, load_jsonl
) -> None:
    for bad in load_jsonl(fixtures_dir / "invalid" / "inputs.jsonl"):
        resp = client.post("/executions", json=bad)
        assert resp.status_code == 422

    empty_payload = client.post(
        "/executions",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "u1",
            "category": "knowledge-query",
            "payload": {},
        },
    )
    assert empty_payload.status_code == 422
    assert empty_payload.json()["error_code"] == "PERMANENT_TASK_ERROR"
    assert empty_payload.json()["completed_steps"] == ["receive"]

    assert client.get("/executions/does-not-exist").status_code == 404
    assert client.post("/executions/does-not-exist/resume").status_code == 404

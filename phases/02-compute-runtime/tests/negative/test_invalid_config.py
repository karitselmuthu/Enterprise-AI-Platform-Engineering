"""Negative tests verifying fail-fast config validation and invalid task inputs."""

import pytest
from config.settings import RuntimeConfigError, load_runtime_settings


@pytest.mark.negative
def test_invalid_configuration_fixtures_fail_startup(load_json) -> None:
    cases = load_json("invalid/configs.json")
    assert len(cases) == 6
    for case in cases:
        with pytest.raises(RuntimeConfigError):
            load_runtime_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_invalid_task_payload_rejected_with_422(client) -> None:
    bad = client.post(
        "/tasks/execute",
        json={"tenant_id": "acme-fin", "actor_id": "u1", "category": "bad-cat"},
    )
    assert bad.status_code == 422

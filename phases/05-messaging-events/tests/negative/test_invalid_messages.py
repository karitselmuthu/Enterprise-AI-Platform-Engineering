"""Negative tests for invalid configs and malformed message inputs."""

import pytest
from config.settings import MessagingConfigError, load_messaging_settings
from fastapi.testclient import TestClient


@pytest.mark.negative
def test_invalid_configs_rejected(fixtures_dir, load_json) -> None:
    for case in load_json(fixtures_dir / "invalid" / "configs.json"):
        with pytest.raises(MessagingConfigError):
            load_messaging_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_invalid_publish_payloads_rejected_422(
    client: TestClient, fixtures_dir, load_jsonl
) -> None:
    for bad in load_jsonl(fixtures_dir / "invalid" / "messages.jsonl"):
        resp = client.post("/messages/publish", json=bad)
        assert resp.status_code == 422

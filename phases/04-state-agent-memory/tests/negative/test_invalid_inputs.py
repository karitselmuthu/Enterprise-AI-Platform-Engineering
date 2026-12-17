"""Negative tests for invalid configs, TTL limits, and missing keys."""

import pytest
from config.settings import StateConfigError, load_state_settings
from fastapi.testclient import TestClient


@pytest.mark.negative
def test_invalid_configs_rejected(fixtures_dir, load_json) -> None:
    for case in load_json(fixtures_dir / "invalid" / "configs.json"):
        with pytest.raises(StateConfigError):
            load_state_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_ttl_limit_extra_fields_and_missing_key_404(client: TestClient) -> None:
    over_ttl = client.put(
        "/state/acme-fin/too-long",
        json={"data": {"x": 1}, "ttl_seconds": 9999999},
    )
    assert over_ttl.status_code == 422
    assert over_ttl.json()["error_code"] == "TTL_LIMIT_EXCEEDED"

    extra = client.put(
        "/state/acme-fin/bad-body",
        json={"data": {"x": 1}, "unexpected": True},
    )
    assert extra.status_code == 422

    assert client.get("/state/acme-fin/missing-key").status_code == 404

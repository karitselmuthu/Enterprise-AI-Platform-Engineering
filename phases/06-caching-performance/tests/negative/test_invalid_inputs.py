"""Negative tests for invalid configs, malformed keys, and TTL bounds."""

import json
from pathlib import Path

import pytest
from config.settings import CacheConfigError, load_cache_settings
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_invalid_config_fixtures_fail_fast() -> None:
    cases = json.loads((FIXTURES_DIR / "invalid" / "configs.json").read_text(encoding="utf-8"))
    for case in cases["invalid_overrides"]:
        with pytest.raises(CacheConfigError):
            load_cache_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_invalid_request_payloads_return_422(client: TestClient) -> None:
    lines = (FIXTURES_DIR / "invalid" / "inputs.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        payload = json.loads(line)
        res = client.post("/workload/read", json=payload)
        assert res.status_code == 422, f"Expected 422 for {payload}, got {res.status_code}"


@pytest.mark.negative
def test_invalidate_without_resource_key_or_tenant_flag_rejected(client: TestClient) -> None:
    res = client.post(
        "/cache/invalidate",
        json={"tenant_id": "acme-fin", "namespace": "policy", "all_for_tenant": False},
    )
    assert res.status_code == 422
    assert res.json()["error_code"] == "RESOURCE_KEY_REQUIRED"

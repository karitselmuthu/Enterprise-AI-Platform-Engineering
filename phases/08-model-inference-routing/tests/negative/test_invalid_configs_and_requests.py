"""Negative tests for invalid inference configs, request payloads, and token bounds."""

import json
from pathlib import Path

import pytest
from config.settings import InferenceConfigError, load_inference_settings
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


@pytest.mark.negative
def test_invalid_inference_configs_fail_fast() -> None:
    data = json.loads((FIXTURES_DIR / "invalid" / "configs.json").read_text(encoding="utf-8"))
    for case in data["invalid_overrides"]:
        with pytest.raises(InferenceConfigError):
            load_inference_settings(env_overrides=case["env"])


@pytest.mark.negative
def test_invalid_inference_requests_return_422(client: TestClient) -> None:
    lines = (FIXTURES_DIR / "invalid" / "requests.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        res = client.post("/inference/complete", json=json.loads(line))
        assert res.status_code == 422, res.text


@pytest.mark.negative
def test_max_tokens_above_preferred_model_without_fallback_returns_422(
    client: TestClient,
) -> None:
    res = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "classification",
            "preferred_model": "fast-lite",
            "max_tokens": 4000,
            "allow_fallback": False,
            "prompt": "Classify oversized token budget request",
        },
    )
    assert res.status_code == 422
    assert res.json()["error_code"] == "MAX_TOKENS_EXCEEDED"

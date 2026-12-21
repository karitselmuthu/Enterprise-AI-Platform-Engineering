"""Edge-case boundary tests for input caps, multi-token outputs, and role limits."""

import pytest
from application.main import create_security_app
from config.settings import load_security_settings
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_exact_max_input_boundary_and_oversized_rejection() -> None:
    cfg = load_security_settings(env_overrides={"SEC_MAX_INPUT_CHARS": "25"})
    with TestClient(create_security_app(settings=cfg)) as tc:
        ok = tc.post("/guardrails/input", json={"text": "a" * 25})
        assert ok.status_code == 200
        assert ok.json()["safe"] is True

        too_long = tc.post("/guardrails/input", json={"text": "a" * 26})
        assert too_long.status_code == 200
        assert too_long.json()["safe"] is False
        assert too_long.json()["reason_code"] == "INPUT_TOO_LARGE"


@pytest.mark.edge_case
def test_pii_redaction_toggle_still_redacts_secret_tokens() -> None:
    cfg = load_security_settings(env_overrides={"SEC_PII_REDACTION_ENABLED": "false"})
    with TestClient(create_security_app(settings=cfg)) as tc:
        token_sample = "eaipe_sec_" + "edge9988"
        resp = tc.post(
            "/guardrails/output",
            json={"text": f"Notify alice@example.com with marker {token_sample}"},
        )
        assert resp.status_code == 200
        assert "alice@example.com" in resp.json()["sanitized_text"]
        assert token_sample not in resp.json()["sanitized_text"]
        assert resp.json()["redacted_fields"] == ["secret_token"]

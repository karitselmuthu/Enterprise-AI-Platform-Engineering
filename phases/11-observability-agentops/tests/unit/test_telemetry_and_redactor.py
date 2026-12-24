"""Unit tests for Phase 11 settings loader, telemetry redactor, and prompt registry."""

from pathlib import Path

import pytest
from config.settings import ObservabilityConfigError, load_observability_settings
from handlers.redactor import sanitize_attributes


def test_load_observability_settings_and_fail_fast(tmp_path: Path) -> None:
    cfg = load_observability_settings()
    assert cfg.port == 8011
    assert cfg.min_eval_score == 0.75
    assert "prompt-v1.2" in cfg.active_prompt_versions

    with pytest.raises(ObservabilityConfigError):
        load_observability_settings(config_path=tmp_path / "missing.yaml")
    with pytest.raises(ObservabilityConfigError):
        load_observability_settings(env_overrides={"OBS_MIN_EVAL_SCORE": "1.5"})


def test_telemetry_redactor_masks_keys_emails_and_tokens() -> None:
    sample_tok = "sk-" + "obsunittest123456"
    cleaned = sanitize_attributes(
        {
            "authorization": "Bearer abc",
            "nested": {"note": f"Contact bob@acme.com with {sample_tok}"},
            "safe_count": 3,
        }
    )
    assert cleaned["authorization"] == "[REDACTED]"
    assert "bob@acme.com" not in cleaned["nested"]["note"]
    assert sample_tok not in cleaned["nested"]["note"]
    assert cleaned["safe_count"] == 3


def test_telemetry_redactor_masks_cards_and_indian_ids() -> None:
    cleaned = sanitize_attributes({"note": "4111 1111 1111 1111 / ABCPE1234F / 98765 43210"})
    assert cleaned["note"] == "[REDACTED_CARD] / [REDACTED_PAN] / [REDACTED_PHONE]"

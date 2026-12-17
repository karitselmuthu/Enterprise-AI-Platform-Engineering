"""Unit tests for Phase 06 YAML configuration and SSM TTL adapter."""

from unittest.mock import MagicMock

import pytest
from config.settings import CacheConfigError, CacheSettings, load_cache_settings
from handlers.ssm_config_adapter import fetch_ttl_from_ssm


def test_load_cache_settings_defaults() -> None:
    cfg = load_cache_settings(env_overrides={})
    assert isinstance(cfg, CacheSettings)
    assert cfg.phase_name == "06-caching-performance"
    assert cfg.port == 8006
    assert cfg.max_entries == 256
    assert cfg.default_ttl_seconds == 60.0


def test_load_cache_settings_rejects_invalid_values() -> None:
    with pytest.raises(CacheConfigError):
        load_cache_settings(env_overrides={"CACHE_PORT": "99999"})
    with pytest.raises(CacheConfigError):
        load_cache_settings(env_overrides={"CACHE_MAX_ENTRIES": "0"})
    with pytest.raises(CacheConfigError):
        load_cache_settings(
            env_overrides={"CACHE_DEFAULT_TTL_SECONDS": "120", "CACHE_MAX_TTL_SECONDS": "60"}
        )
    with pytest.raises(CacheConfigError):
        load_cache_settings(env_overrides={"CACHE_ORIGIN_DELAY_MS": "-1"})


def test_fetch_ttl_from_ssm_parses_parameter_value() -> None:
    cfg = load_cache_settings(env_overrides={})
    mock_ssm = MagicMock()
    mock_ssm.get_parameter.return_value = {"Parameter": {"Value": "45.5"}}

    ttl = fetch_ttl_from_ssm(cfg, param_name="/eaipe/phase06/default_ttl_seconds", client=mock_ssm)
    assert ttl == 45.5
    mock_ssm.get_parameter.assert_called_once_with(Name="/eaipe/phase06/default_ttl_seconds")

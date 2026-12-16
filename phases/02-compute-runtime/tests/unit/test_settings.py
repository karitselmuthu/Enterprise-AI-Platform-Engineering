"""Unit tests for Phase 02 RuntimeSettings configuration loading."""

import pytest
from config.settings import load_runtime_settings


@pytest.mark.unit
def test_load_runtime_settings_defaults_and_overrides() -> None:
    defaults = load_runtime_settings(env_overrides={})
    assert defaults.port == 8002
    assert defaults.max_concurrent_tasks == 8
    assert defaults.memory_limit_mb == 256

    custom = load_runtime_settings(
        env_overrides={
            "RUNTIME_PORT": "9002",
            "RUNTIME_MAX_CONCURRENT_TASKS": "4",
            "RUNTIME_MEMORY_LIMIT_MB": "512",
        }
    )
    assert custom.port == 9002
    assert custom.max_concurrent_tasks == 4
    assert custom.memory_limit_mb == 512

"""Unit tests for Phase 14 configuration loader and isolated phase symbol loader."""

from pathlib import Path

import pytest
from config.settings import IntegrationConfigError, load_integration_settings
from handlers.phase_loader import load_phase_symbols


def test_load_integration_settings_and_fail_fast(tmp_path: Path) -> None:
    cfg = load_integration_settings()
    assert cfg.port == 8014
    assert cfg.e2e_p95_latency_ms == 250.0

    with pytest.raises(IntegrationConfigError):
        load_integration_settings(config_path=tmp_path / "missing.yaml")
    with pytest.raises(IntegrationConfigError):
        load_integration_settings(env_overrides={"PLATFORM_E2E_P95_MS": "-10"})


def test_load_phase_symbols_isolates_adjacent_layers() -> None:
    p10 = load_phase_symbols(
        "10-security-governance", {"config.settings": ["load_security_settings"]}
    )
    p13 = load_phase_symbols("13-finops", {"config.settings": ["load_finops_settings"]})
    assert p10["load_security_settings"]().port == 8010
    assert p13["load_finops_settings"]().port == 8013

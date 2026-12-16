"""Smoke test verifying 12-reliability-disaster-recovery scaffold configuration."""

import importlib.util
from pathlib import Path

import pytest


@pytest.mark.unit
def test_phase_settings_load() -> None:
    settings_path = Path(__file__).resolve().parents[2] / "src" / "config" / "settings.py"
    spec = importlib.util.spec_from_file_location("phase_settings", settings_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    settings = module.PhaseSettings()
    assert settings.phase_name == "12-reliability-disaster-recovery"

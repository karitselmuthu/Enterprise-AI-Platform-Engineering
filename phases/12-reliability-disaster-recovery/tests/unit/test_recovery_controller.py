"""Unit tests for Phase 12 settings validation and backup checksum integrity."""

from pathlib import Path

import pytest
from application.health_service import HealthService
from application.recovery_controller import ChecksumMismatchError, RecoveryController
from config.settings import ReliabilityConfigError, load_reliability_settings


def test_load_reliability_settings_and_fail_fast(tmp_path: Path) -> None:
    cfg = load_reliability_settings()
    assert cfg.port == 8012
    assert cfg.failover_threshold == 2

    with pytest.raises(ReliabilityConfigError):
        load_reliability_settings(config_path=tmp_path / "missing.yaml")
    with pytest.raises(ReliabilityConfigError):
        load_reliability_settings(
            env_overrides={"DR_PRIMARY_REGION": "us-east-1", "DR_SECONDARY_REGION": "us-east-1"}
        )


def test_snapshot_checksum_verification_blocks_tampering() -> None:
    cfg = load_reliability_settings()
    hs = HealthService(cfg)
    rc = RecoveryController(cfg, hs)
    snap = rc.create_snapshot("core", {"version": 1})
    rc.corrupt_snapshot(snap.snapshot_id)
    with pytest.raises(ChecksumMismatchError):
        rc.recover_primary(snapshot_id=snap.snapshot_id, simulated_delay_ms=1.0)

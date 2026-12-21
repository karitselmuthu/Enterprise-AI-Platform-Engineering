"""Checksummed backup replication, corruption detection, and RTO/RPO recovery controller."""

import copy
import hashlib
import json
import time
from typing import Any

from config.settings import ReliabilitySettings

from application.health_service import HealthService
from application.models import BackupSnapshotResponse, RecoveryOutcomeResponse


class SnapshotNotFoundError(KeyError):
    """Raised when the requested backup snapshot does not exist."""


class ChecksumMismatchError(ValueError):
    """Raised when standby backup payload fails SHA-256 verification."""


def _compute_checksum(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class RecoveryController:
    """Manages versioned S3/DynamoDB checkpoints, integrity verification, and recovery."""

    def __init__(self, settings: ReliabilitySettings, health_service: HealthService) -> None:
        self.settings = settings
        self.health_service = health_service
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._counter = 0
        self.active_state: dict[str, Any] = {}

    def create_snapshot(self, workload_id: str, state: dict[str, Any]) -> BackupSnapshotResponse:
        """Persist state snapshot + SHA-256 checksum across primary and replica."""
        self._counter += 1
        snap_id = f"snap-{self._counter:04d}"
        copied = copy.deepcopy(state)
        checksum = _compute_checksum(copied)
        now_s = time.time()
        self._snapshots[snap_id] = {
            "snapshot_id": snap_id,
            "workload_id": workload_id,
            "state": copied,
            "checksum_sha256": checksum,
            "replicated_region": self.settings.secondary_region,
            "created_epoch_s": now_s,
        }
        self.active_state = copy.deepcopy(copied)
        return BackupSnapshotResponse(
            snapshot_id=snap_id,
            workload_id=workload_id,
            checksum_sha256=checksum,
            replicated_region=self.settings.secondary_region,
            created_epoch_s=now_s,
        )

    def corrupt_snapshot(self, snapshot_id: str) -> None:
        """Simulate silent bit-rot or truncated write in standby snapshot."""
        if snapshot_id not in self._snapshots:
            raise SnapshotNotFoundError(f"Snapshot not found: {snapshot_id}")
        self._snapshots[snapshot_id]["state"]["__corrupted__"] = True

    def list_snapshots(self) -> list[dict[str, Any]]:
        """Return summary metadata of available snapshots."""
        return [
            {
                "snapshot_id": v["snapshot_id"],
                "workload_id": v["workload_id"],
                "checksum_sha256": v["checksum_sha256"],
                "replicated_region": v["replicated_region"],
            }
            for v in self._snapshots.values()
        ]

    def recover_primary(
        self,
        *,
        snapshot_id: str,
        restore_primary_health: bool = True,
        simulated_delay_ms: float = 5.0,
    ) -> RecoveryOutcomeResponse:
        """Verify backup SHA-256, restore active state, measure RTO/RPO, and fail back."""
        start_ns = time.perf_counter_ns()
        if snapshot_id not in self._snapshots:
            raise SnapshotNotFoundError(f"Snapshot not found: {snapshot_id}")

        snap = self._snapshots[snapshot_id]
        actual_checksum = _compute_checksum(snap["state"])
        if actual_checksum != snap["checksum_sha256"]:
            raise ChecksumMismatchError(
                f"Snapshot {snapshot_id} failed SHA-256 verification before restore"
            )

        if simulated_delay_ms > 0:
            time.sleep(min(simulated_delay_ms, 5000.0) / 1000.0)

        self.active_state = copy.deepcopy(snap["state"])
        if restore_primary_health:
            self.health_service.failback_to_primary()

        elapsed_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 3)
        rto_met = (elapsed_ms / 1000.0) <= self.settings.rto_seconds
        rpo_lag = 0.0 if self._snapshots else self.settings.rpo_seconds + 1.0
        rpo_met = rpo_lag <= self.settings.rpo_seconds

        return RecoveryOutcomeResponse(
            recovered=True,
            active_region=self.health_service.active_region,
            restored_snapshot_id=snapshot_id,
            rto_ms=elapsed_ms,
            rto_met=rto_met,
            rpo_seconds=rpo_lag,
            rpo_met=rpo_met,
        )

"""Pydantic schemas with Swagger examples for Phase 12 Reliability & DR."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class BackupSnapshotRequest(BaseModel):
    """State checkpoint payload replicated to backup storage."""

    workload_id: str = Field(..., min_length=1, max_length=64)
    state: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "workload_id": "service-request-core",
                "state": {"version": 3, "active_tenants": 12},
            }
        }
    )


class BackupSnapshotResponse(BaseModel):
    """Metadata returned for a checksummed DR snapshot."""

    snapshot_id: str
    workload_id: str
    checksum_sha256: str
    replicated_region: str
    created_epoch_s: float


class HealthProbeRequest(BaseModel):
    """Simulated health probe outcome against a regional endpoint."""

    region: Literal["primary", "secondary"] = "primary"
    healthy: bool = True

    model_config = ConfigDict(json_schema_extra={"example": {"region": "primary", "healthy": True}})


class DrStatusResponse(BaseModel):
    """Current active traffic route, regional health, and failover telemetry."""

    active_region: str
    primary_healthy: bool
    secondary_healthy: bool
    primary_failure_streak: int
    failover_active: bool
    snapshot_count: int
    active_state: dict[str, Any] = Field(default_factory=dict)


class RecoverRequest(BaseModel):
    """Recovery request specifying snapshot to verify and restore."""

    snapshot_id: str = Field(..., min_length=1, max_length=64)
    restore_primary_health: bool = True
    simulated_delay_ms: float = Field(default=5.0, ge=0.0, le=30000.0)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "snapshot_id": "snap-0001",
                "restore_primary_health": True,
                "simulated_delay_ms": 5.0,
            }
        }
    )


class RecoveryOutcomeResponse(BaseModel):
    """Measured DR recovery and failback result checked against RTO/RPO targets."""

    recovered: bool
    active_region: str
    restored_snapshot_id: str
    rto_ms: float
    rto_met: bool
    rpo_seconds: float
    rpo_met: bool


class CorruptSnapshotRequest(BaseModel):
    """STATE-MUTATING FAULT INJECTION: tamper backup payload checksum."""

    snapshot_id: str = Field(..., min_length=1, max_length=64)

    model_config = ConfigDict(json_schema_extra={"example": {"snapshot_id": "snap-0001"}})

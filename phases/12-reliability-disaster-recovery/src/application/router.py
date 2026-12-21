"""FastAPI routes for Phase 12 Reliability, Failover & Disaster Recovery."""

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from application.health_service import AllRegionsUnavailableError
from application.models import (
    BackupSnapshotRequest,
    BackupSnapshotResponse,
    CorruptSnapshotRequest,
    DrStatusResponse,
    HealthProbeRequest,
    RecoverRequest,
    RecoveryOutcomeResponse,
)
from application.recovery_controller import ChecksumMismatchError, SnapshotNotFoundError


def build_reliability_router() -> APIRouter:
    """Create FastAPI router for health probes, snapshots, failover, and recovery."""
    router = APIRouter()

    @router.get(
        "/dr/status",
        response_model=DrStatusResponse,
        summary="Inspect regional failover status and active state",
        description="Returns current active region, failure streak, and backup count.",
    )
    async def get_status(request: Request) -> DrStatusResponse:
        c = request.app.state.container
        hs = c.health_service
        rc = c.recovery_controller
        return DrStatusResponse(
            active_region=hs.active_region,
            primary_healthy=hs.primary_healthy,
            secondary_healthy=hs.secondary_healthy,
            primary_failure_streak=hs.primary_failure_streak,
            failover_active=hs.failover_active,
            snapshot_count=len(rc.list_snapshots()),
            active_state=rc.active_state,
        )

    @router.post(
        "/dr/snapshots",
        response_model=BackupSnapshotResponse,
        summary="Create replicated SHA-256 verified backup checkpoint",
        description="Saves current workload state and SHA-256 checksum across regions.",
    )
    async def create_snapshot(
        payload: BackupSnapshotRequest,
        request: Request,
    ) -> BackupSnapshotResponse:
        return request.app.state.container.recovery_controller.create_snapshot(
            payload.workload_id, payload.state
        )

    @router.post(
        "/dr/probe",
        summary="Record regional health probe and evaluate failover threshold",
        description=(
            "STATE-MUTATING FAILOVER PROBE: shifts traffic to secondary region once primary "
            "reaches failover_threshold consecutive failures; returns 503 if both regions fail."
        ),
    )
    async def probe_region(payload: HealthProbeRequest, request: Request) -> dict[str, Any]:
        hs = request.app.state.container.health_service
        try:
            route = hs.record_probe(region=payload.region, healthy=payload.healthy)
        except AllRegionsUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "ALL_REGIONS_UNAVAILABLE", "message": str(exc)},
            ) from exc
        return {
            "active_region": route,
            "failover_active": hs.failover_active,
            "primary_failure_streak": hs.primary_failure_streak,
        }

    @router.post(
        "/dr/snapshots/corrupt",
        summary="Inject checksum corruption into a snapshot for DR testing",
        description="STATE-MUTATING FAULT INJECTION ENDPOINT: tampers standby snapshot state.",
    )
    async def corrupt_snapshot(payload: CorruptSnapshotRequest, request: Request) -> dict[str, str]:
        rc = request.app.state.container.recovery_controller
        try:
            rc.corrupt_snapshot(payload.snapshot_id)
        except SnapshotNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail={"error_code": "SNAPSHOT_NOT_FOUND", "message": str(exc)},
            ) from exc
        return {"status": "corrupted", "snapshot_id": payload.snapshot_id}

    @router.post(
        "/dr/recover",
        response_model=RecoveryOutcomeResponse,
        summary="Verify backup checksum, restore state, and fail back to primary",
        description=(
            "Validates snapshot SHA-256 before restoring state and returning active route to "
            "primary. Returns 422 CHECKSUM_MISMATCH on corrupt snapshots and 404 when missing."
        ),
    )
    async def recover(payload: RecoverRequest, request: Request) -> RecoveryOutcomeResponse:
        rc = request.app.state.container.recovery_controller
        try:
            return rc.recover_primary(
                snapshot_id=payload.snapshot_id,
                restore_primary_health=payload.restore_primary_health,
                simulated_delay_ms=payload.simulated_delay_ms,
            )
        except SnapshotNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail={"error_code": "SNAPSHOT_NOT_FOUND", "message": str(exc)},
            ) from exc
        except ChecksumMismatchError as exc:
            raise HTTPException(
                status_code=422,
                detail={"error_code": "CHECKSUM_MISMATCH", "message": str(exc)},
            ) from exc

    return router

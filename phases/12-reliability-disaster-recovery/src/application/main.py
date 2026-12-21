"""FastAPI entrypoint and dependency container for Phase 12 Reliability & DR."""

import sys
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI

PHASE_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PHASE_ROOT / "src"
REPO_ROOT = PHASE_ROOT.parents[1]
for entry in (
    str(SRC_ROOT),
    str(REPO_ROOT / "shared" / "src"),
    str(REPO_ROOT / "reference-app" / "src"),
):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from config.settings import ReliabilitySettings, load_reliability_settings  # noqa: E402

from application.health_service import HealthService  # noqa: E402
from application.recovery_controller import RecoveryController  # noqa: E402
from application.router import build_reliability_router  # noqa: E402


@dataclass
class ReliabilityContainer:
    """In-process container wiring Phase 12 health and DR recovery controllers."""

    settings: ReliabilitySettings
    health_service: HealthService
    recovery_controller: RecoveryController


def create_reliability_app(settings: ReliabilitySettings | None = None) -> FastAPI:
    """Build configured FastAPI application for 12-reliability-disaster-recovery."""
    resolved = settings or load_reliability_settings()
    hs = HealthService(settings=resolved)
    rc = RecoveryController(settings=resolved, health_service=hs)

    app = FastAPI(
        title="Phase 12 — Reliability, Failover & Disaster Recovery",
        version="0.12.0",
        description=(
            "Regional failure-domain health probes, Route53-style threshold failover, "
            "SHA-256 verified backups, and RTO/RPO recovery."
        ),
    )
    app.state.container = ReliabilityContainer(
        settings=resolved,
        health_service=hs,
        recovery_controller=rc,
    )

    @app.get("/health", summary="Health check", description="Returns DR controller health.")
    async def health() -> dict[str, str]:
        return {"status": "healthy", "phase": resolved.phase_name}

    @app.get("/ready", summary="Readiness check", description="Reports regional routing readiness.")
    async def ready() -> dict[str, str]:
        c: ReliabilityContainer = app.state.container
        if not c.health_service.primary_healthy and not c.health_service.secondary_healthy:
            return {"status": "unavailable", "phase": resolved.phase_name}
        return {"status": "ready", "active_region": c.health_service.active_region}

    app.include_router(build_reliability_router())
    return app


app = create_reliability_app()

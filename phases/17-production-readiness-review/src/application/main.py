"""FastAPI entrypoint and lifespan container for Phase 17 Production-Readiness Review."""

import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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

from config.settings import PhaseSettings, load_prr_settings  # noqa: E402
from handlers.aws_governance_adapter import GovernanceAwsAdapter  # noqa: E402

from application.prr_engine import ProductionReadinessEngine  # noqa: E402
from application.router import build_prr_router  # noqa: E402


@dataclass
class PRRContainer:
    """In-process container holding PRR engine and governance AWS adapter."""

    settings: PhaseSettings
    adapter: GovernanceAwsAdapter
    engine: ProductionReadinessEngine


def create_prr_app(settings: PhaseSettings | None = None) -> FastAPI:
    """Build configured FastAPI service for Enterprise Production-Readiness Review."""
    resolved = settings or load_prr_settings()
    adapter = GovernanceAwsAdapter(resolved)
    engine = ProductionReadinessEngine(settings=resolved, adapter=adapter, repo_root=REPO_ROOT)

    @asynccontextmanager
    async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield

    app = FastAPI(
        title="Phase 17 — Enterprise Architecture & Production-Readiness Review",
        version="0.17.0",
        description=(
            "Cross-platform architecture, DevSecOps, reliability, FinOps, and runbook readiness "
            "gate tracking open risks and operational sign-offs."
        ),
        lifespan=_lifespan,
    )
    app.state.container = PRRContainer(settings=resolved, adapter=adapter, engine=engine)

    @app.get("/health", summary="Health check (read-only)", description="Returns Phase 17 health.")
    async def health() -> dict[str, str]:
        return {"status": "healthy", "phase": resolved.phase_name}

    @app.get(
        "/ready",
        summary="Readiness check (read-only)",
        description="Reports ready once PRR risk register & collector initialize.",
    )
    async def ready() -> dict[str, Any]:
        return {
            "status": "ready",
            "tracked_risks": len(engine.risks),
            "budget_limit_usd": resolved.monthly_budget_limit_usd,
        }

    app.include_router(build_prr_router())
    return app


app = create_prr_app()

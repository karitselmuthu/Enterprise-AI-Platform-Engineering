"""FastAPI entrypoint and dependency container for Phase 13 FinOps & Cost Optimization."""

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

from config.settings import FinOpsSettings, load_finops_settings  # noqa: E402

from application.budget_evaluator import BudgetEvaluator  # noqa: E402
from application.cost_service import CostService  # noqa: E402
from application.router import build_finops_router  # noqa: E402


@dataclass
class FinOpsContainer:
    """In-process container wiring Phase 13 cost attribution and budget evaluation."""

    settings: FinOpsSettings
    cost_service: CostService
    budget_evaluator: BudgetEvaluator


def create_finops_app(settings: FinOpsSettings | None = None) -> FastAPI:
    """Build configured FastAPI application for 13-finops."""
    resolved = settings or load_finops_settings()
    cs = CostService(settings=resolved)
    be = BudgetEvaluator(settings=resolved, cost_service=cs)

    app = FastAPI(
        title="Phase 13 — FinOps & Cost Optimization",
        version="0.13.0",
        description=(
            "Per-tenant and per-model AI cost attribution, mandatory tag enforcement, "
            "threshold budget alerting, and optimization hints."
        ),
    )
    app.state.container = FinOpsContainer(
        settings=resolved,
        cost_service=cs,
        budget_evaluator=be,
    )

    @app.get("/health", summary="Health check", description="Returns FinOps service health.")
    async def health() -> dict[str, str]:
        return {"status": "healthy", "phase": resolved.phase_name}

    @app.get(
        "/ready", summary="Readiness check", description="Reports billing collector readiness."
    )
    async def ready() -> dict[str, str]:
        c: FinOpsContainer = app.state.container
        if c.cost_service.outage:
            return {"status": "degraded", "phase": resolved.phase_name}
        return {"status": "ready", "phase": resolved.phase_name}

    app.include_router(build_finops_router())
    return app


app = create_finops_app()

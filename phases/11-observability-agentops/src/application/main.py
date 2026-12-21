"""FastAPI entrypoint and dependency container for Phase 11 Observability & AgentOps."""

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

from config.settings import ObservabilitySettings, load_observability_settings  # noqa: E402

from application.evaluator import EvaluationService  # noqa: E402
from application.router import build_observability_router  # noqa: E402
from application.telemetry import TelemetryService  # noqa: E402


@dataclass
class ObservabilityContainer:
    """In-process container wiring Phase 11 telemetry and evaluation services."""

    settings: ObservabilitySettings
    telemetry_service: TelemetryService
    evaluation_service: EvaluationService


def create_observability_app(settings: ObservabilitySettings | None = None) -> FastAPI:
    """Build configured FastAPI application for 11-observability-agentops."""
    resolved = settings or load_observability_settings()
    ts = TelemetryService(settings=resolved)
    ev = EvaluationService(settings=resolved)

    app = FastAPI(
        title="Phase 11 — Observability, AgentOps, Evaluation & LLMOps",
        version="0.11.0",
        description=(
            "Correlated logs/traces/metrics, zero-secret redaction, prompt versioning, "
            "and evaluation gates."
        ),
    )
    app.state.container = ObservabilityContainer(
        settings=resolved,
        telemetry_service=ts,
        evaluation_service=ev,
    )

    @app.get("/health", summary="Health check", description="Returns service health status.")
    async def health() -> dict[str, str]:
        return {"status": "healthy", "phase": resolved.phase_name}

    @app.get(
        "/ready",
        summary="Readiness check",
        description="Reports ready or buffering when telemetry exporter outage is active.",
    )
    async def ready() -> dict[str, str]:
        c: ObservabilityContainer = app.state.container
        if c.telemetry_service.exporter_outage:
            return {"status": "buffering", "phase": resolved.phase_name}
        return {"status": "ready", "phase": resolved.phase_name}

    app.include_router(build_observability_router())
    return app


app = create_observability_app()

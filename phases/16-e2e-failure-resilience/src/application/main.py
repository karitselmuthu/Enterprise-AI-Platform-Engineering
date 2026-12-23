"""FastAPI entrypoint and lifespan container for Phase 16 E2E Failure & Resilience."""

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

from config.settings import PhaseSettings, load_resilience_settings  # noqa: E402
from handlers.aws_adapters import ResilienceAwsAdapter  # noqa: E402

from application.router import build_resilience_router  # noqa: E402
from application.workflow_engine import ResilienceWorkflowEngine  # noqa: E402


@dataclass
class ResilienceContainer:
    """In-process container holding Phase 16 adapter and resilient workflow engine."""

    settings: PhaseSettings
    adapter: ResilienceAwsAdapter
    engine: ResilienceWorkflowEngine


def create_resilience_app(settings: PhaseSettings | None = None) -> FastAPI:
    """Build configured FastAPI service connecting API Gateway -> Step Functions -> DDB/S3."""
    resolved = settings or load_resilience_settings()
    adapter = ResilienceAwsAdapter(resolved)
    engine = ResilienceWorkflowEngine(settings=resolved, adapter=adapter)

    @asynccontextmanager
    async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield

    app = FastAPI(
        title="Phase 16 — End-to-End Failure & Resilience Validation",
        version="0.16.0",
        description=(
            "API Gateway -> Lambda -> Step Functions -> DynamoDB/S3 workflow with idempotency, "
            "retry/catch recovery, and test-config-gated fault injection."
        ),
        lifespan=_lifespan,
    )
    app.state.container = ResilienceContainer(settings=resolved, adapter=adapter, engine=engine)

    @app.get("/health", summary="Health check (read-only)", description="Returns Phase 16 health.")
    async def health() -> dict[str, str]:
        return {"status": "healthy", "phase": resolved.phase_name}

    @app.get(
        "/ready",
        summary="Readiness check (read-only)",
        description="Reports ready once workflow ASL state machine and adapters initialize.",
    )
    async def ready() -> dict[str, Any]:
        states = len(engine.asl_definition.get("States", {}))
        return {
            "status": "ready" if states > 0 else "initializing",
            "asl_states": states,
            "allow_fault_injection": resolved.allow_fault_injection,
        }

    app.include_router(build_resilience_router())
    return app


app = create_resilience_app()

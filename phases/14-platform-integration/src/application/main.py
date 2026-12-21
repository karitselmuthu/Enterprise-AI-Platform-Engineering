"""FastAPI entrypoint and lifespan container for Phase 14 Platform Integration."""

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

from config.settings import PlatformIntegrationSettings, load_integration_settings  # noqa: E402

from application.platform_runtime import PlatformRuntime  # noqa: E402
from application.router import build_platform_router  # noqa: E402


@dataclass
class IntegrationContainer:
    """In-process container holding Phase 14 composed PlatformRuntime."""

    settings: PlatformIntegrationSettings
    runtime: PlatformRuntime


def create_integration_app(settings: PlatformIntegrationSettings | None = None) -> FastAPI:
    """Build configured FastAPI application composing Phases 01-13 for Gate E."""
    resolved = settings or load_integration_settings()
    runtime = PlatformRuntime(settings=resolved)

    @asynccontextmanager
    async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
        runtime.start()
        try:
            yield
        finally:
            runtime.stop()

    app = FastAPI(
        title="Phase 14 — Cross-Layer Platform Integration (Gate E)",
        version="0.14.0",
        description="Unified end-to-end Gate E composition harness across platform layers 01-13.",
        lifespan=_lifespan,
    )
    app.state.container = IntegrationContainer(settings=resolved, runtime=runtime)

    @app.get("/health", summary="Health check", description="Returns Phase 14 harness health.")
    async def health() -> dict[str, str]:
        return {"status": "healthy", "phase": resolved.phase_name}

    @app.get(
        "/ready",
        summary="Readiness check",
        description="Reports ready once all 13 layer clients are mounted.",
    )
    async def ready() -> dict[str, Any]:
        c: IntegrationContainer = app.state.container
        return {
            "status": "ready" if c.runtime.clients else "initializing",
            "layers": len(c.runtime.clients),
        }

    app.include_router(build_platform_router())
    return app


app = create_integration_app()

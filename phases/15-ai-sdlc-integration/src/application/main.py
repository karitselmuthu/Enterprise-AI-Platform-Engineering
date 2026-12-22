"""FastAPI entrypoint and lifespan container for Phase 15 AI SDLC Integration (Gate F)."""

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

from config.settings import AiSdlcSettings, load_sdlc_settings  # noqa: E402
from handlers.platform_bridge import PlatformBridge  # noqa: E402

from application.router import build_sdlc_router  # noqa: E402
from application.sdlc_orchestrator import SdlcOrchestrator  # noqa: E402


@dataclass
class AiSdlcContainer:
    """In-process container holding Phase 15 AI SDLC orchestrator and PlatformBridge."""

    settings: AiSdlcSettings
    orchestrator: SdlcOrchestrator


def create_sdlc_app(settings: AiSdlcSettings | None = None) -> FastAPI:
    """Build configured FastAPI application running Gate F AI SDLC over Phases 01-14."""
    resolved = settings or load_sdlc_settings()
    bridge = PlatformBridge(default_workload=resolved.default_workload)
    orchestrator = SdlcOrchestrator(settings=resolved, bridge=bridge)

    @asynccontextmanager
    async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
        orchestrator.start()
        try:
            yield
        finally:
            orchestrator.stop()

    app = FastAPI(
        title="Phase 15 — AI SDLC Application Integration (Gate F)",
        version="0.15.0",
        description="Closed-loop AI SDLC workflow (triage..sre) composed over Phases 01-14.",
        lifespan=_lifespan,
    )
    app.state.container = AiSdlcContainer(settings=resolved, orchestrator=orchestrator)

    @app.get("/health", summary="Health check", description="Returns Phase 15 AI SDLC health.")
    async def health() -> dict[str, str]:
        return {"status": "healthy", "phase": resolved.phase_name}

    @app.get(
        "/ready",
        summary="Readiness check",
        description="Reports ready once the Phase 14 bridge mounts all 13 platform layers.",
    )
    async def ready() -> dict[str, Any]:
        clients = app.state.container.orchestrator.bridge.clients
        return {
            "status": "ready" if clients else "initializing",
            "layers": len(clients),
        }

    app.include_router(build_sdlc_router())
    return app


app = create_sdlc_app()

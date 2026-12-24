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
from handlers.localstack_clients import LocalPlatformAdapter  # noqa: E402
from handlers.platform_bridge import PlatformBridge  # noqa: E402

from application.artifacts import ArtifactStore  # noqa: E402
from application.evaluation import EvaluationGate  # noqa: E402
from application.golden import GoldenEvaluator, load_golden_cases  # noqa: E402
from application.pipeline import CandidatePipeline  # noqa: E402
from application.promotion import PromotionManager  # noqa: E402
from application.rollback import RollbackManager  # noqa: E402
from application.router import build_sdlc_router  # noqa: E402
from application.sdlc_orchestrator import SdlcOrchestrator  # noqa: E402
from application.state import CandidateStateStore  # noqa: E402


@dataclass
class AiSdlcContainer:
    """In-process container holding Phase 15 AI SDLC orchestrator, candidate pipeline & bridge."""

    settings: AiSdlcSettings
    orchestrator: SdlcOrchestrator
    pipeline: CandidatePipeline


def create_sdlc_app(settings: AiSdlcSettings | None = None) -> FastAPI:
    """Build configured FastAPI application running Gate F AI SDLC over Phases 01-14."""
    resolved = settings or load_sdlc_settings()
    bridge = PlatformBridge(default_workload=resolved.default_workload)
    adapter = LocalPlatformAdapter(
        use_localstack=resolved.use_localstack,
        endpoint_url=resolved.localstack_endpoint,
        aws_region=resolved.aws_region,
    )
    state_store = CandidateStateStore()
    artifacts = ArtifactStore(adapter=adapter)
    evaluator = EvaluationGate(min_eval_score=resolved.min_eval_score)
    # A separate platform instance keeps test traffic out of live state, budgets, and metrics.
    golden_bridge = PlatformBridge(
        default_workload=f"{resolved.default_workload}-golden", offline_evaluation=True
    )
    golden = GoldenEvaluator(execute=golden_bridge.execute, cases=load_golden_cases())
    rollback_mgr = RollbackManager()
    promoter = PromotionManager(state_store=state_store, rollback_manager=rollback_mgr)
    pipeline = CandidatePipeline(
        adapter=adapter,
        state_store=state_store,
        artifacts=artifacts,
        evaluator=evaluator,
        golden=golden,
        promoter=promoter,
        rollback_mgr=rollback_mgr,
    )
    orchestrator = SdlcOrchestrator(settings=resolved, bridge=bridge, adapter=adapter)

    @asynccontextmanager
    async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
        orchestrator.start()
        try:
            yield
        finally:
            orchestrator.stop()
            golden_bridge.stop()

    app = FastAPI(
        title="Phase 15 — AI SDLC Application Integration (Gate F)",
        version="0.15.0",
        description="Closed-loop AI SDLC workflow and candidate pipeline over Phases 01-14.",
        lifespan=_lifespan,
    )
    app.state.container = AiSdlcContainer(
        settings=resolved, orchestrator=orchestrator, pipeline=pipeline
    )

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

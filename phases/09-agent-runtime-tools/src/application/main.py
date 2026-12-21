"""FastAPI entrypoint and component wiring for Phase 09 Agent Runtime & Tools."""

from dataclasses import dataclass

from config.settings import AgentRuntimeSettings, load_agent_settings
from fastapi import FastAPI
from handlers.planner import DefaultSyntheticPlanner, PlannerCallback
from handlers.session_store import AgentSessionStore

from application.agent_runtime import AgentRuntime
from application.router import create_agent_router
from application.tool_registry import ToolRegistry


@dataclass
class AgentContainer:
    """Holds live Phase 09 registry, store, planner, and runtime components."""

    settings: AgentRuntimeSettings
    registry: ToolRegistry
    store: AgentSessionStore
    planner: DefaultSyntheticPlanner
    runtime: AgentRuntime


def create_agent_app(
    settings: AgentRuntimeSettings | None = None,
    planner_fn: PlannerCallback | None = None,
) -> FastAPI:
    """Initialize and wire the Phase 09 FastAPI Agent Runtime & Tool Execution service."""
    cfg = settings or load_agent_settings()
    registry = ToolRegistry()
    store = AgentSessionStore(cfg)
    planner = DefaultSyntheticPlanner()
    runtime = AgentRuntime(cfg, registry, store, planner, planner_fn=planner_fn)

    app = FastAPI(
        title="Enterprise AI Platform — Phase 09 Agent Runtime & Tool Execution",
        version="0.9.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.container = AgentContainer(
        settings=cfg,
        registry=registry,
        store=store,
        planner=planner,
        runtime=runtime,
    )
    app.include_router(create_agent_router(cfg, registry, planner, runtime))
    return app


app = create_agent_app()

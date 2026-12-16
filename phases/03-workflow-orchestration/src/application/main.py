"""FastAPI entrypoint and component wiring for Phase 03 Workflow Orchestration."""

from dataclasses import dataclass

from config.settings import WorkflowSettings, load_workflow_settings
from fastapi import FastAPI
from handlers.orchestrator import WorkflowOrchestrator
from handlers.state_store import ExecutionStore
from handlers.task_handlers import TaskHandlerRegistry

from application.router import create_workflow_router


@dataclass
class OrchestratorContainer:
    """Holds live Phase 03 orchestrator dependencies for testing and inspection."""

    settings: WorkflowSettings
    store: ExecutionStore
    handlers: TaskHandlerRegistry
    orchestrator: WorkflowOrchestrator


def create_workflow_app(settings: WorkflowSettings | None = None) -> FastAPI:
    """Initialize and wire the Phase 03 FastAPI workflow orchestrator."""
    cfg = settings or load_workflow_settings()
    store = ExecutionStore(max_active_executions=cfg.max_active_executions)
    handlers = TaskHandlerRegistry(failover_enabled=cfg.failover_enabled)
    orchestrator = WorkflowOrchestrator(cfg, store, handlers)

    app = FastAPI(
        title="Enterprise AI Platform — Phase 03 Workflow Orchestration",
        version="0.3.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.container = OrchestratorContainer(
        settings=cfg,
        store=store,
        handlers=handlers,
        orchestrator=orchestrator,
    )
    app.include_router(create_workflow_router(cfg, store, handlers, orchestrator))
    return app


app = create_workflow_app()

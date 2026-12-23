"""FastAPI entrypoint and component wiring for Phase 04 State & Agent Memory."""

from contextlib import asynccontextmanager
from dataclasses import dataclass

from config.settings import StateSettings, load_state_settings
from fastapi import FastAPI
from handlers.storage_backend import (
    DynamoDBStateBackend,
    SQLiteStateBackend,
    StateBackend,
)

from application.memory_service import MemoryService
from application.router import create_state_router
from application.state_service import StateService


@dataclass
class StateContainer:
    """Holds live Phase 04 storage, state, and memory components for inspection."""

    settings: StateSettings
    backend: StateBackend
    state_service: StateService
    memory_service: MemoryService


def create_state_app(
    settings: StateSettings | None = None,
    backend: StateBackend | None = None,
) -> FastAPI:
    """Initialize and wire the Phase 04 FastAPI State & Agent Memory service."""
    cfg = settings or load_state_settings()
    if backend is None:
        backend = (
            DynamoDBStateBackend(cfg)
            if cfg.backend == "dynamodb"
            else SQLiteStateBackend(cfg)
        )
    state_service = StateService(cfg, backend)
    memory_service = MemoryService(cfg, backend)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        backend.close()

    app = FastAPI(
        title="Enterprise AI Platform — Phase 04 State & Agent Memory",
        version="0.4.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )
    app.state.container = StateContainer(
        settings=cfg,
        backend=backend,
        state_service=state_service,
        memory_service=memory_service,
    )
    app.include_router(create_state_router(cfg, backend, state_service, memory_service))
    return app


app = create_state_app()

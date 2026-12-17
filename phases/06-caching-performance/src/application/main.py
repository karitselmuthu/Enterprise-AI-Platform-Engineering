"""FastAPI entrypoint and component wiring for Phase 06 Caching & Performance."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from config.settings import CacheSettings, load_cache_settings
from fastapi import FastAPI

from application.cache_service import CacheService
from application.router import create_cache_router
from application.workload import DeterministicWorkload


@dataclass
class CacheContainer:
    """Holds live Phase 06 workload and cache service for inspection."""

    settings: CacheSettings
    workload: DeterministicWorkload
    cache_service: CacheService


def create_cache_app(
    settings: CacheSettings | None = None,
    origin_reader: Callable[[str, str, str], dict[str, Any]] | None = None,
) -> FastAPI:
    """Initialize and wire the Phase 06 FastAPI Caching & Performance service."""
    cfg = settings or load_cache_settings()
    workload = DeterministicWorkload(
        origin_delay_ms=cfg.origin_delay_ms,
        origin_reader=origin_reader,
    )
    cache_service = CacheService(cfg, workload)

    app = FastAPI(
        title="Enterprise AI Platform — Phase 06 Caching & Performance",
        version="0.6.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.container = CacheContainer(
        settings=cfg,
        workload=workload,
        cache_service=cache_service,
    )
    app.include_router(create_cache_router(cfg, cache_service))
    return app


app = create_cache_app()

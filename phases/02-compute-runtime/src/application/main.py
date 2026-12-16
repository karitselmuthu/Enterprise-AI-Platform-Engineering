"""FastAPI application entrypoint and lifespan manager for Phase 02 Runtime."""

import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from uuid import uuid4

from config.settings import RuntimeSettings, load_runtime_settings
from fastapi import FastAPI
from handlers.shutdown import ShutdownController
from handlers.task_runner import TaskRunner
from handlers.telemetry import RuntimeTelemetry

from application.lifecycle import RuntimeLifecycle
from application.router import create_runtime_router


@dataclass
class RuntimeContainer:
    """Holds Phase 02 runtime components for operational and test control."""

    settings: RuntimeSettings
    telemetry: RuntimeTelemetry
    lifecycle: RuntimeLifecycle
    task_runner: TaskRunner
    shutdown_controller: ShutdownController


def create_runtime_app(
    settings: RuntimeSettings | None = None,
    instance_id: str | None = None,
    auto_ready: bool = True,
) -> FastAPI:
    """Create and configure the Phase 02 FastAPI runtime workload."""
    cfg = settings or load_runtime_settings()
    inst_id = instance_id or f"rt-{uuid4().hex[:8]}"
    telemetry = RuntimeTelemetry(instance_id=inst_id)
    lifecycle = RuntimeLifecycle(instance_id=inst_id, telemetry=telemetry)
    task_runner = TaskRunner(settings=cfg, lifecycle=lifecycle, telemetry=telemetry)
    shutdown_ctrl = ShutdownController(settings=cfg, lifecycle=lifecycle, telemetry=telemetry)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        telemetry.emit("INFO", "runtime_starting", port=cfg.port)
        if cfg.startup_delay_seconds > 0:
            time.sleep(cfg.startup_delay_seconds)
        if auto_ready:
            lifecycle.mark_ready()
        yield
        if lifecycle.state not in {"stopped"}:
            shutdown_ctrl.initiate_shutdown(reason="LIFESPAN_EXIT")

    app = FastAPI(
        title="Enterprise AI Platform — Phase 02 Compute & Runtime",
        version="0.2.0",
        lifespan=lifespan,
    )
    app.state.runtime = RuntimeContainer(
        settings=cfg,
        telemetry=telemetry,
        lifecycle=lifecycle,
        task_runner=task_runner,
        shutdown_controller=shutdown_ctrl,
    )
    app.include_router(
        create_runtime_router(
            settings=cfg,
            lifecycle=lifecycle,
            task_runner=task_runner,
            shutdown_controller=shutdown_ctrl,
        )
    )
    return app


app = create_runtime_app()

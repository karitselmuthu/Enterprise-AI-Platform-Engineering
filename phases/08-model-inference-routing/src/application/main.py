"""FastAPI entrypoint and component wiring for Phase 08 Model Inference & Routing."""

from dataclasses import dataclass

from config.settings import InferenceSettings, load_inference_settings
from fastapi import FastAPI
from providers.base import ModelProvider
from providers.bedrock_adapter import BedrockProviderAdapter
from providers.mock_provider import MockModelProvider

from application.inference_service import InferenceService
from application.model_router import ModelRouter
from application.router import create_inference_router


@dataclass
class InferenceContainer:
    """Holds live Phase 08 provider, router, and service components for inspection."""

    settings: InferenceSettings
    provider: ModelProvider
    model_router: ModelRouter
    inference_service: InferenceService


def create_inference_app(
    settings: InferenceSettings | None = None,
    provider: ModelProvider | None = None,
) -> FastAPI:
    """Initialize and wire the Phase 08 FastAPI Inference & Routing service."""
    cfg = settings or load_inference_settings()
    if provider is None:
        provider = (
            BedrockProviderAdapter(cfg)
            if cfg.provider_backend == "bedrock"
            else MockModelProvider(tuple(cfg.models.keys()))
        )
    model_router = ModelRouter(cfg, provider)
    inference_service = InferenceService(cfg, provider, model_router)

    app = FastAPI(
        title="Enterprise AI Platform — Phase 08 Model Inference & Routing",
        version="0.8.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.container = InferenceContainer(
        settings=cfg,
        provider=provider,
        model_router=model_router,
        inference_service=inference_service,
    )
    app.include_router(create_inference_router(cfg, provider, inference_service))
    return app


app = create_inference_app()

"""FastAPI entrypoint and dependency wiring for Phase 07 Data Ingestion & RAG."""

from dataclasses import dataclass
from typing import Any

from config.settings import RagSettings, load_rag_settings
from fastapi import FastAPI
from handlers.embedder import Embedder, build_embedder
from handlers.vector_store import (
    InMemoryVectorIndex,
    OpenSearchVectorIndex,
    S3DocumentAdapter,
    VectorIndex,
)

from application.ingestion_service import IngestionService
from application.retrieval_service import RetrievalService
from application.router import create_rag_router


@dataclass
class RagContainer:
    """Holds live Phase 07 ingestion, embedding, index, and retrieval components."""

    settings: RagSettings
    s3_store: S3DocumentAdapter
    embedder: Embedder
    vector_index: VectorIndex
    ingestion: IngestionService
    retrieval: RetrievalService


def create_rag_app(
    settings: RagSettings | None = None,
    s3_client: Any | None = None,
    vector_index: VectorIndex | None = None,
    embedder: Embedder | None = None,
) -> FastAPI:
    """Initialize and wire the Phase 07 FastAPI Data Ingestion & RAG service."""
    cfg = settings or load_rag_settings()
    if s3_client is None and cfg.enable_s3_mirror:
        s3_client = S3DocumentAdapter.create_boto3_client(cfg)
    s3_store = S3DocumentAdapter(cfg, s3_client=s3_client)
    resolved_embedder = embedder or build_embedder(cfg)
    if vector_index is None:
        vector_index = (
            OpenSearchVectorIndex(cfg)
            if cfg.vector_backend == "opensearch"
            else InMemoryVectorIndex()
        )
    ingestion = IngestionService(cfg, s3_store, resolved_embedder, vector_index)
    retrieval = RetrievalService(cfg, resolved_embedder, vector_index)

    app = FastAPI(
        title="Enterprise AI Platform — Phase 07 Data Ingestion & Enterprise RAG",
        version="0.7.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.container = RagContainer(
        settings=cfg,
        s3_store=s3_store,
        embedder=resolved_embedder,
        vector_index=vector_index,
        ingestion=ingestion,
        retrieval=retrieval,
    )
    app.include_router(
        create_rag_router(cfg, s3_store, resolved_embedder, vector_index, ingestion, retrieval)
    )
    return app


app = create_rag_app()

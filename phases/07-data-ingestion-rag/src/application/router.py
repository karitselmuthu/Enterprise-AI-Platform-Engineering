"""FastAPI routes with Swagger summaries and fault-injection notes for Phase 07 RAG."""

from config.settings import RagSettings
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from handlers.embedder import DeterministicEmbedder
from handlers.vector_store import InMemoryVectorIndex, S3DocumentAdapter

from application.ingestion_service import IngestionService, RagServiceError
from application.models import (
    IngestDocumentRequest,
    IngestDocumentResponse,
    ProbeStatus,
    RagMetrics,
    ReindexRequest,
    ReindexResponse,
    RetrieveQueryRequest,
    RetrieveQueryResponse,
    ToggleRagDependenciesRequest,
)
from application.retrieval_service import RetrievalService


def create_rag_router(
    settings: RagSettings,
    s3_store: S3DocumentAdapter,
    embedder: DeterministicEmbedder,
    vector_index: InMemoryVectorIndex,
    ingestion: IngestionService,
    retrieval: RetrievalService,
) -> APIRouter:
    """Build APIRouter for Phase 07 document ingestion, retrieval, re-indexing, and probes."""
    router = APIRouter()

    @router.get("/", summary="Service metadata and Phase 07 endpoint directory")
    async def root() -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content={
                "service": settings.phase_name,
                "s3_bucket": settings.s3_bucket_name,
                "endpoints": {
                    "docs": "/docs",
                    "health": "/health",
                    "ready": "/ready",
                    "ingest_document": "POST /documents/ingest",
                    "reindex_tenant": "POST /documents/reindex",
                    "retrieve": "POST /rag/retrieve",
                    "toggle_dependencies": "POST /rag/toggle",
                    "metrics": "GET /metrics",
                },
            },
        )

    @router.get("/health", response_model=ProbeStatus, summary="Liveness probe")
    def health() -> ProbeStatus:
        return ProbeStatus(service=settings.phase_name, status="ok", checks={"service": "ok"})

    @router.get(
        "/ready",
        response_model=ProbeStatus,
        summary="Readiness probe (503 when embedder or vector index unavailable)",
    )
    def ready() -> JSONResponse:
        emb_ok = embedder.is_available()
        idx_ok = vector_index.is_available()
        all_ok = emb_ok and idx_ok
        payload = ProbeStatus(
            service=settings.phase_name,
            status="ready" if all_ok else "not_ready",
            checks={
                "embedder": "ok" if emb_ok else "unavailable",
                "vector_index": "ok" if idx_ok else "unavailable",
            },
        )
        return JSONResponse(
            status_code=200 if all_ok else 503,
            content=payload.model_dump(mode="json"),
        )

    @router.post(
        "/documents/ingest",
        response_model=IngestDocumentResponse,
        summary="Validate, persist raw S3 doc, chunk, embed, and index (or deduplicate)",
        description=(
            "Set simulate_corrupt=true or upload empty/oversized content to test negative guards. "
            "Re-ingesting modified content for the same doc_id bumps doc_version and evicts old "
            "chunks automatically."
        ),
    )
    def ingest_document(req: IngestDocumentRequest) -> JSONResponse:
        try:
            res = ingestion.ingest(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except RagServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/documents/reindex",
        response_model=ReindexResponse,
        summary="[Recovery] Rebuild indexed chunks for a tenant from stored raw S3 documents",
        description=(
            "Safely replays raw S3 objects after an embedding or vector index outage without "
            "requiring client re-uploads."
        ),
    )
    def reindex_tenant(req: ReindexRequest) -> JSONResponse:
        try:
            res = ingestion.reindex_tenant(req.tenant_id)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except RagServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/rag/retrieve",
        response_model=RetrieveQueryResponse,
        summary="Retrieve top-k tenant & ACL filtered passages with citations or no-answer",
        description=(
            "Defaults allowed_classifications to ['public', 'internal']. Queries scoring below "
            "min_similarity return answered=false and no_answer_reason='NO_RELEVANT_CHUNKS'."
        ),
    )
    def retrieve(req: RetrieveQueryRequest) -> JSONResponse:
        try:
            res = retrieval.retrieve(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except RagServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/rag/toggle",
        summary="[Fault Injection] Toggle embedder and vector index availability",
        description=(
            "Use false to inject 503 dependency failures. Restore both to true and call "
            "POST /documents/reindex if documents failed indexing during outage."
        ),
    )
    def toggle_dependencies(req: ToggleRagDependenciesRequest) -> JSONResponse:
        embedder.set_available(req.embedder_available)
        vector_index.set_available(req.index_available)
        return JSONResponse(
            status_code=200,
            content={
                "embedder_available": req.embedder_available,
                "index_available": req.index_available,
            },
        )

    @router.get("/metrics", response_model=RagMetrics, summary="Read ingestion & retrieval metrics")
    def metrics() -> RagMetrics:
        ing = ingestion.stats()
        ret = retrieval.stats()
        return RagMetrics(
            embedder_available=embedder.is_available(),
            index_available=vector_index.is_available(),
            raw_documents_stored=s3_store.total_count(),
            indexed_chunks=vector_index.count(),
            ingested_count=ing["ingested_count"],
            deduplicated_count=ing["deduplicated_count"],
            failed_ingestions=ing["failed_ingestions"],
            queries_total=ret["queries_total"],
            no_answer_queries=ret["no_answer_queries"],
            reindexed_count=ing["reindexed_count"],
        )

    return router

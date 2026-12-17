"""Typed Pydantic contracts and Swagger examples for Phase 07 Data Ingestion & RAG."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ClassificationLevel = Literal["public", "internal", "restricted"]


class IngestDocumentRequest(BaseModel):
    """Input document payload accepted by the RAG ingestion pipeline."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "doc_id": "sla-policy-2026",
                "title": "Enterprise SLA Tier Gold Policy",
                "content_type": "text/markdown",
                "content": (
                    "# Gold SLA Policy\n"
                    "Gold tier requests must complete within 200ms P95 latency and retain audit "
                    "logs for 365 days across primary and standby regions."
                ),
                "source_uri": "s3://eaipe-phase07-documents-local/acme-fin/sla-policy-2026.md",
                "classification": "internal",
                "simulate_corrupt": False,
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    doc_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    title: str = Field(..., min_length=1, max_length=200)
    content_type: str = Field(default="text/markdown", min_length=3, max_length=64)
    content: str = Field(...)
    source_uri: str | None = Field(default=None, max_length=256)
    classification: ClassificationLevel = Field(default="internal")
    simulate_corrupt: bool = Field(default=False)


class IngestDocumentResponse(BaseModel):
    """Outcome of parsing, chunking, embedding, and indexing a document."""

    tenant_id: str
    doc_id: str
    doc_version: int
    content_sha256: str
    deduplicated: bool
    chunk_count: int
    stale_chunks_removed: int
    s3_key: str
    status: Literal["INDEXED"]
    latency_ms: float
    ingested_at: datetime


class RetrieveQueryRequest(BaseModel):
    """Grounded retrieval query with ACL classification filtering and threshold."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "query": "What is the Gold SLA latency and audit log retention period?",
                "top_k": 3,
                "min_similarity": 0.15,
                "allowed_classifications": ["public", "internal"],
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    query: str = Field(..., min_length=2, max_length=512)
    top_k: int = Field(default=3, ge=1, le=20)
    min_similarity: float | None = Field(default=None, ge=0.0, le=1.0)
    allowed_classifications: list[ClassificationLevel] = Field(
        default_factory=lambda: ["public", "internal"]
    )


class CitationRef(BaseModel):
    """Exact source attribution returned with grounded retrieval hits."""

    doc_id: str
    doc_version: int
    chunk_id: str
    source_uri: str
    score: float


class RetrievalHit(BaseModel):
    """Ranked retrieved passage exceeding the similarity threshold."""

    chunk_id: str
    doc_id: str
    doc_version: int
    title: str
    classification: ClassificationLevel
    source_uri: str
    score: float
    excerpt: str


class RetrieveQueryResponse(BaseModel):
    """Grounded retrieval response supporting citations or explicit no-answer abstention."""

    tenant_id: str
    query: str
    answered: bool
    no_answer_reason: str | None = None
    context_text: str
    hits: list[RetrievalHit]
    citations: list[CitationRef]
    latency_ms: float


class ReindexRequest(BaseModel):
    """Rebuild indexed vector chunks for a tenant from stored raw S3 documents."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"tenant_id": "acme-fin"}},
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")


class ReindexResponse(BaseModel):
    """Summary of index recovery from stored S3 documents."""

    tenant_id: str
    reindexed_documents: int
    total_chunks_indexed: int


class ToggleRagDependenciesRequest(BaseModel):
    """Fault-injection toggle for embedding service and vector index availability."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"embedder_available": True, "index_available": True}},
    )

    embedder_available: bool = Field(default=True)
    index_available: bool = Field(default=True)


class RagMetrics(BaseModel):
    """Operational telemetry exposed at GET /metrics."""

    embedder_available: bool
    index_available: bool
    raw_documents_stored: int
    indexed_chunks: int
    ingested_count: int
    deduplicated_count: int
    failed_ingestions: int
    queries_total: int
    no_answer_queries: int
    reindexed_count: int


class ProbeStatus(BaseModel):
    """Standard liveness and readiness envelope."""

    service: str
    status: str
    checks: dict[str, str]

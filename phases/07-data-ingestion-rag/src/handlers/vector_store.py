"""S3 raw document adapter and in-memory cosine vector store with version eviction."""

from dataclasses import dataclass
from datetime import datetime
from threading import Lock
from typing import Any

import boto3
from application.models import ClassificationLevel
from config.settings import RagSettings

from handlers.embedder import cosine_similarity


class IndexUnavailableError(Exception):
    """Raised when the vector index backend is unavailable (HTTP 503)."""


@dataclass(frozen=True)
class RawS3Document:
    """Durable raw document stored prior to chunking/indexing so rebuilds recover cleanly."""

    tenant_id: str
    doc_id: str
    doc_version: int
    title: str
    content_type: str
    content: str
    content_sha256: str
    source_uri: str
    s3_key: str
    classification: ClassificationLevel
    ingested_at: datetime


@dataclass(frozen=True)
class IndexedChunk:
    """Vector chunk indexed for tenant + classification filtered retrieval."""

    chunk_id: str
    tenant_id: str
    doc_id: str
    doc_version: int
    chunk_index: int
    title: str
    text: str
    classification: ClassificationLevel
    source_uri: str
    embedding: tuple[float, ...]


class S3DocumentAdapter:
    """Stores raw uploaded documents in memory and optionally mirrors them to S3/LocalStack."""

    def __init__(self, settings: RagSettings, s3_client: Any | None = None) -> None:
        self._settings = settings
        self._s3_client = s3_client
        self._lock = Lock()
        self._latest: dict[tuple[str, str], RawS3Document] = {}

    def get_latest(self, tenant_id: str, doc_id: str) -> RawS3Document | None:
        with self._lock:
            return self._latest.get((tenant_id, doc_id))

    def put_raw(self, record: RawS3Document) -> None:
        with self._lock:
            self._latest[(record.tenant_id, record.doc_id)] = record
        if self._s3_client is not None:
            self._s3_client.put_object(
                Bucket=self._settings.s3_bucket_name,
                Key=record.s3_key,
                Body=record.content.encode("utf-8"),
                ContentType=record.content_type,
            )

    def list_for_tenant(self, tenant_id: str) -> list[RawS3Document]:
        with self._lock:
            return [doc for (tid, _), doc in self._latest.items() if tid == tenant_id]

    def total_count(self) -> int:
        with self._lock:
            return len(self._latest)

    @staticmethod
    def create_boto3_client(settings: RagSettings) -> Any:
        is_local = settings.environment in {"local", "localstack"}
        endpoint = settings.localstack_endpoint if is_local else None
        return boto3.client("s3", region_name=settings.aws_region, endpoint_url=endpoint)


class InMemoryVectorIndex:
    """Thread-safe cosine similarity vector index simulating OpenSearch locally."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._available = True
        self._chunks: dict[str, IndexedChunk] = {}

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def upsert_document_chunks(
        self,
        tenant_id: str,
        doc_id: str,
        chunks: list[IndexedChunk],
    ) -> int:
        """Atomically replace all prior chunks for (tenant_id, doc_id), preventing stale reads."""
        with self._lock:
            if not self._available:
                raise IndexUnavailableError("Vector index backend unavailable")
            stale_keys = [
                cid
                for cid, chunk in self._chunks.items()
                if chunk.tenant_id == tenant_id and chunk.doc_id == doc_id
            ]
            for cid in stale_keys:
                del self._chunks[cid]
            for chunk in chunks:
                self._chunks[chunk.chunk_id] = chunk
            return len(stale_keys)

    def search(
        self,
        tenant_id: str,
        query_vector: tuple[float, ...],
        allowed_classifications: set[ClassificationLevel],
        top_k: int,
        min_similarity: float,
    ) -> list[tuple[IndexedChunk, float]]:
        """Score filtered chunks and return top-k matches meeting min_similarity."""
        with self._lock:
            if not self._available:
                raise IndexUnavailableError("Vector index backend unavailable")
            candidates = [
                c
                for c in self._chunks.values()
                if c.tenant_id == tenant_id and c.classification in allowed_classifications
            ]

        scored: list[tuple[IndexedChunk, float]] = []
        for chunk in candidates:
            score = cosine_similarity(query_vector, chunk.embedding)
            if score >= min_similarity:
                scored.append((chunk, score))

        scored.sort(key=lambda pair: (-pair[1], pair[0].chunk_id))
        return scored[:top_k]

    def count(self) -> int:
        with self._lock:
            return len(self._chunks)

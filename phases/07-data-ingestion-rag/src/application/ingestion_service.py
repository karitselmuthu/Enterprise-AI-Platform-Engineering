"""Document ingestion, deduplication, stale eviction, and re-index recovery service."""

import json
import time
from datetime import UTC, datetime
from threading import Lock

from config.settings import RagSettings
from handlers.chunker import chunk_text
from handlers.embedder import Embedder, EmbeddingUnavailableError
from handlers.parser import DocumentValidationError, parse_document
from handlers.vector_store import (
    IndexedChunk,
    IndexUnavailableError,
    RawS3Document,
    S3DocumentAdapter,
    VectorIndex,
)
from platform_shared.logging import get_logger

from application.models import (
    IngestDocumentRequest,
    IngestDocumentResponse,
    ReindexResponse,
)


class RagServiceError(Exception):
    """Domain error mapped to clean HTTP error envelopes."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


class IngestionService:
    """Coordinates document validation, raw persistence, chunking, embedding, and indexing."""

    def __init__(
        self,
        settings: RagSettings,
        s3_store: S3DocumentAdapter,
        embedder: Embedder,
        vector_index: VectorIndex,
    ) -> None:
        self._settings = settings
        self._s3_store = s3_store
        self._embedder = embedder
        self._vector_index = vector_index
        self._logger = get_logger("07-data-ingestion-rag")
        self._lock = Lock()
        self._indexed_hashes: dict[tuple[str, str], str] = {}
        self._indexed_classifications: dict[tuple[str, str], str] = {}
        self._indexed_chunk_counts: dict[tuple[str, str], int] = {}
        self._ingested_count = 0
        self._deduplicated_count = 0
        self._failed_ingestions = 0
        self._reindexed_count = 0

    def ingest(self, req: IngestDocumentRequest) -> IngestDocumentResponse:
        """Validate, store raw S3 object, chunk, embed, and atomically update vector index."""
        start = time.perf_counter()
        try:
            parsed = parse_document(
                content=req.content,
                content_type=req.content_type,
                max_file_bytes=self._settings.max_file_bytes,
                simulate_corrupt=req.simulate_corrupt,
            )
        except DocumentValidationError as exc:
            with self._lock:
                self._failed_ingestions += 1
            raise RagServiceError(exc.status_code, exc.error_code, exc.message) from exc

        key = (req.tenant_id, req.doc_id)
        existing = self._s3_store.get_latest(req.tenant_id, req.doc_id)

        with self._lock:
            indexed_hash = self._indexed_hashes.get(key)
            indexed_chunks = self._indexed_chunk_counts.get(key, 0)
            if (
                existing is not None
                and indexed_hash == parsed.content_sha256
                and self._indexed_classifications.get(key) == req.classification
            ):
                self._deduplicated_count += 1
                elapsed = round((time.perf_counter() - start) * 1000.0, 3)
                return IngestDocumentResponse(
                    tenant_id=req.tenant_id,
                    doc_id=req.doc_id,
                    doc_version=existing.doc_version,
                    content_sha256=parsed.content_sha256,
                    deduplicated=True,
                    chunk_count=indexed_chunks,
                    stale_chunks_removed=0,
                    s3_key=existing.s3_key,
                    status="INDEXED",
                    latency_ms=elapsed,
                    ingested_at=existing.ingested_at,
                )

        # The index outlives this process, so it decides the next version after a restart.
        try:
            indexed_version = self._vector_index.latest_document_version(req.tenant_id, req.doc_id)
        except IndexUnavailableError as exc:
            with self._lock:
                self._failed_ingestions += 1
            raise RagServiceError(503, "INDEX_UNAVAILABLE", str(exc)) from exc
        stored_version = existing.doc_version if existing is not None else 0
        if (
            existing is not None
            and existing.content_sha256 == parsed.content_sha256
            and stored_version >= indexed_version
        ):
            doc_version = stored_version
        else:
            doc_version = max(stored_version, indexed_version) + 1

        now = datetime.now(UTC)
        s3_key = f"{req.tenant_id}/{req.doc_id}/v{doc_version}/document"
        source_uri = req.source_uri or f"s3://{self._settings.s3_bucket_name}/{s3_key}"
        raw_record = RawS3Document(
            tenant_id=req.tenant_id,
            doc_id=req.doc_id,
            doc_version=doc_version,
            title=req.title,
            content_type=req.content_type,
            content=req.content,
            content_sha256=parsed.content_sha256,
            source_uri=source_uri,
            s3_key=s3_key,
            classification=req.classification,
            ingested_at=now,
        )
        # Persist raw object first so interrupted indexing can recover from S3 cleanly.
        self._s3_store.put_raw(raw_record)

        stale_removed = self._chunk_embed_and_index(raw_record, parsed.normalized_text)
        elapsed = round((time.perf_counter() - start) * 1000.0, 3)
        chunk_count = self._indexed_chunk_counts.get(key, 0)
        self._logger.info(
            json.dumps(
                {
                    "event": "document_indexed",
                    "tenant_id": req.tenant_id,
                    "doc_id": req.doc_id,
                    "doc_version": doc_version,
                    "chunk_count": chunk_count,
                    "stale_chunks_removed": stale_removed,
                }
            )
        )
        return IngestDocumentResponse(
            tenant_id=req.tenant_id,
            doc_id=req.doc_id,
            doc_version=doc_version,
            content_sha256=parsed.content_sha256,
            deduplicated=False,
            chunk_count=chunk_count,
            stale_chunks_removed=stale_removed,
            s3_key=s3_key,
            status="INDEXED",
            latency_ms=elapsed,
            ingested_at=now,
        )

    def reindex_tenant(self, tenant_id: str) -> ReindexResponse:
        """Rebuild vector index entries for a tenant from stored raw S3 documents."""
        docs = self._s3_store.list_for_tenant(tenant_id)
        total_chunks = 0
        for doc in docs:
            parsed = parse_document(
                content=doc.content,
                content_type=doc.content_type,
                max_file_bytes=self._settings.max_file_bytes,
            )
            self._chunk_embed_and_index(doc, parsed.normalized_text)
            total_chunks += self._indexed_chunk_counts.get((doc.tenant_id, doc.doc_id), 0)
        with self._lock:
            self._reindexed_count += len(docs)
        return ReindexResponse(
            tenant_id=tenant_id,
            reindexed_documents=len(docs),
            total_chunks_indexed=total_chunks,
        )

    def _chunk_embed_and_index(self, doc: RawS3Document, normalized_text: str) -> int:
        drafts = chunk_text(
            normalized_text,
            chunk_size_chars=self._settings.chunk_size_chars,
            chunk_overlap_chars=self._settings.chunk_overlap_chars,
        )
        indexed_chunks: list[IndexedChunk] = []
        try:
            for draft in drafts:
                vec = self._embedder.embed(draft.text)
                chunk_id = (
                    f"{doc.tenant_id}:{doc.doc_id}:v{doc.doc_version}:c{draft.chunk_index:03d}"
                )
                indexed_chunks.append(
                    IndexedChunk(
                        chunk_id=chunk_id,
                        tenant_id=doc.tenant_id,
                        doc_id=doc.doc_id,
                        doc_version=doc.doc_version,
                        chunk_index=draft.chunk_index,
                        title=doc.title,
                        text=draft.text,
                        classification=doc.classification,
                        source_uri=doc.source_uri,
                        embedding=vec,
                    )
                )
            stale_removed = self._vector_index.upsert_document_chunks(
                doc.tenant_id, doc.doc_id, indexed_chunks
            )
        except EmbeddingUnavailableError as exc:
            with self._lock:
                self._failed_ingestions += 1
            raise RagServiceError(503, "EMBEDDING_UNAVAILABLE", str(exc)) from exc
        except IndexUnavailableError as exc:
            with self._lock:
                self._failed_ingestions += 1
            raise RagServiceError(503, "INDEX_UNAVAILABLE", str(exc)) from exc

        key = (doc.tenant_id, doc.doc_id)
        with self._lock:
            self._indexed_hashes[key] = doc.content_sha256
            self._indexed_classifications[key] = doc.classification
            self._indexed_chunk_counts[key] = len(indexed_chunks)
            self._ingested_count += 1
        return stale_removed

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {
                "ingested_count": self._ingested_count,
                "deduplicated_count": self._deduplicated_count,
                "failed_ingestions": self._failed_ingestions,
                "reindexed_count": self._reindexed_count,
            }

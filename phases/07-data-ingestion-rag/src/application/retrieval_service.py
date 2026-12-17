"""Grounded vector retrieval service enforcing tenant/ACL scope and no-answer cutoff."""

import json
import time
from threading import Lock

from config.settings import RagSettings
from handlers.embedder import DeterministicEmbedder, EmbeddingUnavailableError
from handlers.vector_store import IndexUnavailableError, InMemoryVectorIndex
from platform_shared.logging import get_logger

from application.ingestion_service import RagServiceError
from application.models import (
    CitationRef,
    RetrievalHit,
    RetrieveQueryRequest,
    RetrieveQueryResponse,
)


class RetrievalService:
    """Executes filtered cosine similarity search returning citations or no-answer."""

    def __init__(
        self,
        settings: RagSettings,
        embedder: DeterministicEmbedder,
        vector_index: InMemoryVectorIndex,
    ) -> None:
        self._settings = settings
        self._embedder = embedder
        self._vector_index = vector_index
        self._logger = get_logger("07-data-ingestion-rag")
        self._lock = Lock()
        self._queries_total = 0
        self._no_answer_queries = 0

    def retrieve(self, req: RetrieveQueryRequest) -> RetrieveQueryResponse:
        """Embed query, enforce tenant + ACL filters, and return grounded hits/citations."""
        start = time.perf_counter()
        threshold = (
            req.min_similarity if req.min_similarity is not None else self._settings.min_similarity
        )

        try:
            query_vec = self._embedder.embed(req.query)
            matches = self._vector_index.search(
                tenant_id=req.tenant_id,
                query_vector=query_vec,
                allowed_classifications=set(req.allowed_classifications),
                top_k=req.top_k,
                min_similarity=threshold,
            )
        except EmbeddingUnavailableError as exc:
            raise RagServiceError(503, "EMBEDDING_UNAVAILABLE", str(exc)) from exc
        except IndexUnavailableError as exc:
            raise RagServiceError(503, "INDEX_UNAVAILABLE", str(exc)) from exc

        hits: list[RetrievalHit] = []
        citations: list[CitationRef] = []
        context_blocks: list[str] = []

        for chunk, score in matches:
            hits.append(
                RetrievalHit(
                    chunk_id=chunk.chunk_id,
                    doc_id=chunk.doc_id,
                    doc_version=chunk.doc_version,
                    title=chunk.title,
                    classification=chunk.classification,
                    source_uri=chunk.source_uri,
                    score=score,
                    excerpt=chunk.text,
                )
            )
            citations.append(
                CitationRef(
                    doc_id=chunk.doc_id,
                    doc_version=chunk.doc_version,
                    chunk_id=chunk.chunk_id,
                    source_uri=chunk.source_uri,
                    score=score,
                )
            )
            context_blocks.append(
                f"[{chunk.doc_id}@v{chunk.doc_version}#{chunk.chunk_index}] {chunk.text}"
            )

        answered = len(hits) > 0
        no_answer_reason = None if answered else "NO_RELEVANT_CHUNKS"
        with self._lock:
            self._queries_total += 1
            if not answered:
                self._no_answer_queries += 1

        elapsed = round((time.perf_counter() - start) * 1000.0, 3)
        self._logger.info(
            json.dumps(
                {
                    "event": "rag_retrieve",
                    "tenant_id": req.tenant_id,
                    "answered": answered,
                    "hits": len(hits),
                    "latency_ms": elapsed,
                }
            )
        )
        return RetrieveQueryResponse(
            tenant_id=req.tenant_id,
            query=req.query,
            answered=answered,
            no_answer_reason=no_answer_reason,
            context_text="\n".join(context_blocks),
            hits=hits,
            citations=citations,
            latency_ms=elapsed,
        )

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {
                "queries_total": self._queries_total,
                "no_answer_queries": self._no_answer_queries,
            }

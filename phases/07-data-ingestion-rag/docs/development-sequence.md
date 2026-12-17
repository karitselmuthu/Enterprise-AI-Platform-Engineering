# Development Sequence — Phase 07

1. `src/config/settings.py` — Config schema and fail-fast bounds validation.
2. `src/application/models.py` — Pydantic request/response contracts with Swagger examples.
3. `src/handlers/parser.py` — Document intake validation and parsing (`txt`, `md`, `json`).
4. `src/handlers/chunker.py` — Overlapping sliding-window chunker.
5. `src/handlers/embedder.py` — Deterministic unit vector embedder + fault toggle.
6. `src/handlers/vector_store.py` — Raw S3 document adapter + cosine similarity vector index.
7. `src/application/ingestion_service.py` — Deduplication, indexing, stale version eviction, re-index recovery.
8. `src/application/retrieval_service.py` — ACL-filtered search, threshold abstention (`no_answer`), citation builder.
9. `src/application/router.py` & `main.py` — FastAPI routes, OpenAPI summaries, probes, metrics.

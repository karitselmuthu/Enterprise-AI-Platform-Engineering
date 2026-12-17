# Code Design — Phase 07

- `settings.py`: Loads YAML + `RAG_*` overrides; rejects invalid chunk overlap (`chunk_overlap_chars >= chunk_size_chars`), bad port, or non-positive limits (`RagConfigError`).
- `parser.py`: Validates content-type, size cap, non-empty whitespace, and JSON parsing (`DocumentValidationError` -> HTTP `413`/`415`/`422`).
- `chunker.py`: Splits text along clean word boundaries when possible with configurable overlap, emitting `ChunkDraft(chunk_index, text, char_start, char_end)`.
- `embedder.py`: Thread-safe feature-hashing unit vector generator (`64`-dim by default) with fault injection (`set_available(False)` -> `EmbeddingUnavailableError` HTTP `503`).
- `vector_store.py`: `S3DocumentAdapter` (raw documents + optional boto3 S3 mirror) and `InMemoryVectorIndex` (atomic version replacement, tenant/ACL cosine search, fault toggle `503`).
- `ingestion_service.py` & `retrieval_service.py`: Coordinates intake, deduplication, re-indexing from S3, retrieval, and structured citation rendering.

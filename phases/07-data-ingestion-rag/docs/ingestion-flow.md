# Ingestion Flow — Phase 07

1. **Intake & Validation:** Enforce `content_type` (`text/plain`, `text/markdown`, `application/json`), UTF-8 non-empty check, byte cap (`max_file_bytes`), and corruption guards (`simulate_corrupt` or invalid JSON).
2. **Hash & Raw Persistence:** Compute normalized SHA-256 hash. If `(tenant_id, doc_id)` exists with the exact same hash and already `INDEXED`, return `deduplicated=true` idempotently. Otherwise increment `doc_version` and save raw document to `S3DocumentAdapter`.
3. **Parse & Chunk:** Extract plain text (`ParserAdapter`), split with `chunk_text(chunk_size_chars, chunk_overlap_chars)`.
4. **Embed & Replace Index:** Generate normalized embeddings via `DeterministicEmbedder` (or fail cleanly on embedding outage) and replace all previous `doc_version` chunks in `InMemoryVectorIndex` (`stale_chunks_removed`).

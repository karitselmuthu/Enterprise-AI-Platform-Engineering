# Scope — Phase 07

## In Scope
- Document intake & validation (`txt`, `md`, `json`) with max size cap (`max_file_bytes`), empty check, corruption detection, and SHA-256 content deduplication.
- Configurable character-based overlapping chunker (`chunk_size_chars`, `chunk_overlap_chars`) preserving document version and chunk offset metadata.
- Deterministic vector embedding + optional fault-injectable embedding/index adapters for testing.
- Cosine similarity retrieval filtered by `tenant_id`, optional `classification` allowlist, and `min_similarity_score` threshold (`no_answer: true` when no chunk qualifies).
- Document re-indexing on version bump (`doc_version`) with automatic stale-chunk eviction so outdated versions are never returned alongside newer revisions.

## Out of Scope
- Live LLM generation / synthesis (deferred to Phase 08 `08-model-inference-routing`).
- Agent tool orchestration & runtime guardrails (Phases 09–10).
- Binary OCR / proprietary PDF rendering engines requiring heavy C++/JVM toolchains on an 8 GB Mac.

# Query & Citation Contract — Phase 07

- **Query (`RetrieveQueryRequest`):** `tenant_id`, `query` (min 2 chars), `top_k` (`1..20`, default `3`), `min_similarity` (`0.0..1.0`, default `0.15`), optional `allowed_classifications` (default `["public", "internal"]`).
- **Response (`RetrieveQueryResponse`):**
  - `answered: bool` (`true` when `len(hits) > 0`)
  - `no_answer_reason: str | None` (`"NO_RELEVANT_CHUNKS"` when `answered=false`)
  - `context_text: str` (formatted grounded passages for Phase 08 LLM prompts)
  - `hits: list[RetrievalHit]` (`chunk_id`, `doc_id`, `doc_version`, `title`, `source_uri`, `score`, `excerpt`)
  - `citations: list[CitationRef]` (`doc_id`, `doc_version`, `chunk_id`, `source_uri`, `score`)
  - `latency_ms: float`

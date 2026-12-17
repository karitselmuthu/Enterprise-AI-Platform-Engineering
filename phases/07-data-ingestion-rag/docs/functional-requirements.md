# Functional Requirements — Phase 07

| ID | Requirement | Endpoint / Module | Acceptance Condition |
| :--- | :--- | :--- | :--- |
| `FR-001` | Validate intake format, size, and encoding | `POST /documents/ingest` | Reject empty (`422`), oversized (`413`), unsupported format (`415`), or corrupt JSON/text (`422`). |
| `FR-002` | Store raw document and compute SHA-256 | `IngestionService` + `S3DocumentAdapter` | Raw object saved; identical hash within tenant flagged `deduplicated=true` unless version bumped cleanly. |
| `FR-003` | Split normalized text into overlapping chunks | `chunk_text()` | Produces deterministic chunks respecting `chunk_size_chars` and `chunk_overlap_chars`. |
| `FR-004` | Embed & index chunks with tenant/version metadata | `DeterministicEmbedder` + `InMemoryVectorIndex` | Each chunk stores unit-normalized vector + `tenant_id`, `doc_id`, `doc_version`, `classification`. |
| `FR-005` | Re-index changed documents cleanly | `PUT` / re-`POST /documents/ingest` | Previous `doc_version` chunks evicted (`stale_chunks_removed`); retrieval serves only latest version. |
| `FR-006` | Execute grounded top-k retrieval with citations | `POST /rag/retrieve` | Returns ordered hits (`score >= min_similarity`) with `citations` + `context_text`. |
| `FR-007` | Explicit no-answer behavior below threshold | `POST /rag/retrieve` | Returns `answered=false`, `no_answer_reason="NO_RELEVANT_CHUNKS"`, empty `hits`/`citations`. |
| `FR-008` | Resume interrupted ingestion or rebuild index | `POST /documents/reindex` | Re-chunks/re-indexes stored raw S3 documents safely when vector index recovers. |
| `FR-009` | Health, readiness & operational metrics | `GET /health`, `/ready`, `/metrics` | Surfaces degraded embedding/index availability (`503` when unavailable) and counts. |

# Document & Chunk Contracts — Phase 07

- **Intake (`IngestDocumentRequest`):** `tenant_id`, `doc_id`, `title`, `content_type` (`text/plain`, `text/markdown`, `application/json`), `content` (UTF-8 string), `source_uri`, `classification` (`public` | `internal` | `restricted`), optional `simulate_corrupt`.
- **Stored Metadata (`DocumentRecord`):** `tenant_id`, `doc_id`, `doc_version`, `content_sha256`, `title`, `source_uri`, `classification`, `chunk_count`, `status` (`INDEXED` | `FAILED_EMBEDDING` | `FAILED_INDEX`), `ingested_at`.
- **Indexed Chunk (`ChunkRecord`):** `chunk_id` (`{tenant_id}:{doc_id}:v{doc_version}:c{idx:03d}`), `tenant_id`, `doc_id`, `doc_version`, `chunk_index`, `text`, `token_estimate`, `classification`, `source_uri`, `embedding` (`tuple[float, ...]`).

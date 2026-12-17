# Recovery Results — Phase 07

- **Index rebuild after outage (`test_reindex_after_outage.py`):** Ingestion failed with `503 INDEX_UNAVAILABLE` while raw S3 object remained safely stored (`raw_documents_stored == 1`, `indexed_chunks == 0`). After restoring dependencies via `/rag/toggle`, `POST /documents/reindex` rebuilt `total_chunks_indexed >= 1` for `reindexed_documents == 1`, and subsequent `/rag/retrieve` returned `answered: true` with exact citation `doc_id: "recovery-policy"`.
- **Stale version cleanup (`test_chunk_boundaries_and_versions.py`):** Re-ingesting `backup-policy` at `doc_version=2` evicted all prior `v1` chunks cleanly and served only `v2` excerpts.

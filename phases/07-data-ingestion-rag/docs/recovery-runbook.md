# Recovery Runbook — Phase 07

## 1. Rebuilding the Vector Index After an Embedding or Index Outage
1. Confirm dependency health: `curl -s http://127.0.0.1:8007/ready | python3 -m json.tool`.
2. Restore embedder/index availability (`POST /rag/toggle` with `{"embedder_available": true, "index_available": true}` locally, or verify Bedrock/OpenSearch endpoints on AWS).
3. Replay stored raw documents for affected tenants:
   ```bash
   curl -s -X POST http://127.0.0.1:8007/documents/reindex -H "Content-Type: application/json" -d '{"tenant_id":"acme-fin"}'
   ```
4. Verify `GET /metrics` shows `indexed_chunks > 0` and test retrieval via `POST /rag/retrieve`.

## 2. Clearing Stale Document Versions
Re-ingest the corrected file using the same `doc_id` (`POST /documents/ingest`); `InMemoryVectorIndex.upsert_document_chunks()` automatically removes prior `doc_version` entries (`stale_chunks_removed > 0`).

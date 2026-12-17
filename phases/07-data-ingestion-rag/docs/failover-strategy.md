# Failover Strategy — Phase 07

1. **Source-of-Truth S3 Raw Durability:** `S3DocumentAdapter.put_raw()` runs prior to embedding/indexing so raw corporate policy files remain intact regardless of downstream Bedrock or OpenSearch failures.
2. **Fail-Closed Grounded Retrieval (`RAG_FAIL_CLOSED=true`):** When embedding or vector search dependencies fail, `/rag/retrieve` returns `503` cleanly rather than letting downstream Phase 08 models fall back silently to ungrounded parametric answers without signaling degraded retrieval.
3. **Outage Readiness Signaling:** `/ready` checks both `embedder.is_available()` and `vector_index.is_available()` so load balancers stop routing traffic to impaired instances immediately.

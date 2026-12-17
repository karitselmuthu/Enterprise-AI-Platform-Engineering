# Test Scenarios Catalogue — Phase 07

| ID | Category | Scenario | Expected Result | Test File |
| :--- | :--- | :--- | :--- | :--- |
| `SC-01` | Unit | Settings validation, chunk overlap, JSON normalization, S3 mirror | Bounds enforced; JSON flattened; S3 `put_object` called | `tests/unit/test_parser_chunker_and_s3.py` |
| `SC-02` | Integration | Ingest `md`/`txt`/`json` fixtures, deduplicate repeat, retrieve w/ citations | `deduplicated=true` on repeat; `answered=true` + citations | `tests/integration/test_ingest_retrieve_and_citations.py` |
| `SC-03` | Integration | Irrelevant query above `min_similarity` | `answered=false`, `no_answer_reason="NO_RELEVANT_CHUNKS"` | `tests/integration/test_ingest_retrieve_and_citations.py` |
| `SC-04` | Negative | Empty/corrupt/bad JSON (`422`), unsupported MIME (`415`), oversized (`413`), bad config | Fail fast with typed error codes | `tests/negative/test_invalid_documents_and_configs.py` |
| `SC-05` | Edge Case | Multi-chunk split & document v2 re-ingestion | Old v1 chunks evicted cleanly; retrieval returns v2 only | `tests/edge_cases/test_chunk_boundaries_and_versions.py` |
| `SC-06` | Failure Inj. | Toggle embedder or index unavailable (`false`) | `503 EMBEDDING_UNAVAILABLE` / `INDEX_UNAVAILABLE`; `/ready` 503 | `tests/failure_injection/test_dependency_outages.py` |
| `SC-07` | Failover | Vector index down during ingest | Raw S3 object persisted (`raw_documents_stored == 1`) | `tests/failover/test_s3_raw_durability_during_index_loss.py` |
| `SC-08` | Recovery | Restore index + `POST /documents/reindex` | Stored S3 doc re-indexed and immediately retrievable | `tests/recovery/test_reindex_after_outage.py` |
| `SC-09` | Performance | 15 ingests + 25 retrievals | P95 ingest `< 100 ms`, P95 retrieve `< 50 ms` | `tests/performance/test_rag_latency.py` |
| `SC-10` | Security | Restricted doc ACL & cross-tenant query isolation | `restricted` hidden by default; zero cross-tenant leaks | `tests/security/test_tenant_and_classification_isolation.py` |

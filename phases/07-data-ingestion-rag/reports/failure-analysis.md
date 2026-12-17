# Failure Analysis — Phase 07

| Failure Case | Test Verification | Observed Outcome | Safeguard |
| :--- | :--- | :--- | :--- |
| Embedding provider outage | `test_dependency_outages.py` | Returns `503 EMBEDDING_UNAVAILABLE`, `/ready` flips to `503` | Prevents unembedded or zero-vector writes |
| Vector index outage | `test_dependency_outages.py`, `test_s3_raw_durability_during_index_loss.py` | Returns `503 INDEX_UNAVAILABLE` while preserving raw S3 doc (`raw_documents_stored == 1`) | Raw durability enables full recovery without re-upload |
| Invalid / corrupt / unsupported docs | `test_invalid_documents_and_configs.py` | Rejects empty/malformed JSON/corrupt (`422`), binary PDF (`415`), oversized (`413`) | Stops malformed content before chunking/S3 write |
| Stale policy version conflict | `test_chunk_boundaries_and_versions.py` | Uploading v2 atomically removes v1 chunks (`stale_chunks_removed == old_chunk_count`) | Guarantees retrieval serves only current policy revision |
| Restricted / cross-tenant query | `test_tenant_and_classification_isolation.py` | Excludes `restricted` docs by default and isolates tenants completely | Pre-filters candidates before cosine scoring |

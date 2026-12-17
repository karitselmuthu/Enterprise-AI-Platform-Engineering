# Non-Functional Requirements — Phase 07

| ID | Category | Target | Measurement Method |
| :--- | :--- | :--- | :--- |
| `NFR-001` | File Size Guard | Reject payloads `> 262144` bytes (`256 KiB` configurable) | Negative & boundary tests (`HTTP 413`) |
| `NFR-002` | Ingestion Latency | `< 100 ms` per policy doc locally | Performance test & API `latency_ms` |
| `NFR-003` | Retrieval Latency | P95 `< 50 ms` over local indexed corpus | `tests/performance/test_rag_latency.py` |
| `NFR-004` | Citation Integrity | `100%` of returned hits include `doc_id`, `doc_version`, `chunk_id`, `source_uri` | Integration & contract tests |
| `NFR-005` | Tenant & ACL Safety | Zero cross-tenant or disallowed classification chunks returned | Security isolation suite (`tests/security/`) |
| `NFR-006` | Resilience & Recovery | Raw S3 documents permit clean re-indexing after vector index outage | Recovery test (`tests/recovery/`) |

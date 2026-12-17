# Metadata Schema — Phase 07

| Field | Level | Purpose |
| :--- | :--- | :--- |
| `tenant_id` | Doc & Chunk | Mandatory partition boundary; enforced on all retrievals & re-indexing |
| `doc_id` | Doc & Chunk | Logical document identifier (e.g., `sec-policy-01`) |
| `doc_version` | Doc & Chunk | Monotonic integer incremented on content mutation (`1, 2, ...`) |
| `content_sha256` | Document | Integrity & duplicate detection fingerprint |
| `classification` | Doc & Chunk | Access tier (`public`, `internal`, `restricted`) used for query ACL filter |
| `source_uri` | Doc & Chunk | Traceable source location returned inside every citation |
| `chunk_id` | Chunk & Citation | `{tenant_id}:{doc_id}:v{doc_version}:c{chunk_index:03d}` |

# Failure Scenarios — Phase 07

| Failure ID | Injected Fault | Observed HTTP / Status | System Safeguard |
| :--- | :--- | :--- | :--- |
| `FI-01` | Embedding provider down | `503 EMBEDDING_UNAVAILABLE`, `/ready` `503` | Rejects cleanly without writing partial vectors |
| `FI-02` | Vector index unavailable | `503 INDEX_UNAVAILABLE`, `/ready` `503` | Preserves raw S3 document (`raw_documents_stored` preserved) for rebuild |
| `FI-03` | Oversized file upload | `413 PAYLOAD_TOO_LARGE` | Enforces `max_file_bytes` before allocation/chunking |
| `FI-04` | Unsupported format (`pdf` binary) | `415 UNSUPPORTED_MEDIA_TYPE` | Rejects unparseable binary formats explicitly |
| `FI-05` | Corrupt JSON or integrity error | `422 MALFORMED_JSON_DOCUMENT` / `CORRUPT_DOCUMENT` | Increments `failed_ingestions` without corrupting index |

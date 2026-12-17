# Edge Cases — Phase 07

1. **Multi-chunk word boundary preservation:** `chunk_text` seeks whitespace before splitting windows and advances `char_start` past leading partial words during overlap so retrieved excerpts stay readable without mid-word truncation.
2. **Stale version eviction (`doc_version` bump):** Updating `doc_id` with changed content increments `doc_version` and atomically removes every prior `doc_version` chunk for `(tenant_id, doc_id)` so outdated policy text never competes with current policy text.
3. **Duplicate unchanged intake vs. retry after outage:** Repeat uploads matching `_indexed_hashes` short-circuit with `deduplicated=true`; however, if an earlier upload stored raw S3 content cleanly and then failed indexing (`503`), a subsequent retry re-runs indexing instead of falsely deduplicating an unindexed document.
4. **Empty & whitespace-only payloads:** Caught before hashing or S3 persistence (`422 EMPTY_DOCUMENT`).

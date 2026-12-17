# Known Limitations — Phase 04 (State and Agent Memory Management)

1. **No Vector / Semantic Similarity Search:** Memory queries are key- and category-scoped (`memory_type`); semantic RAG embeddings and retrieval are built in Phase 07.
2. **No Distributed Cache Invalidator Yet:** Cache synchronization on state/memory updates (`04 + 06`, `B-06`) will be wired when Phase 06 is implemented.
3. **Offline Sandbox SAST Rule Fetch:** `semgrep --config auto` warns locally in offline mode and runs online in GitHub Actions CI.

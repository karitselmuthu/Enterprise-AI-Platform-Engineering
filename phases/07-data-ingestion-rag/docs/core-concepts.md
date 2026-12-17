# Core Concepts — Phase 07

- **Content Hashing & Idempotent Ingestion:** Computing SHA-256 over normalized content avoids re-chunking and duplicating identical revisions while allowing controlled version upgrades when content changes.
- **Overlapping Sliding-Window Chunking:** Splitting text into fixed-size windows with `chunk_overlap_chars` preserves continuity across boundary sentences and improves recall.
- **Grounded Retrieval & Citations:** Returning exact source chunks (`chunk_id`, `doc_id`, `doc_version`, `score`) alongside retrieved text ensures downstream Phase 08 models can cite or abstain accurately.
- **Similarity Threshold & Abstention (`no_answer`):** Rejecting matches below `min_similarity_score` prevents irrelevant noise from entering model prompts.
- **Stale Version Purge:** Re-ingesting `doc_id` at `version N+1` must remove all `version <= N` chunks from the vector index.

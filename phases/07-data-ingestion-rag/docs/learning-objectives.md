# Learning Objectives — Phase 07

- Understand document normalization, encoding validation, content hashing, and duplicate suppression during ingestion.
- Understand overlapping chunk boundaries and why naive hard splits sever cross-sentence context.
- Understand vector normalization, cosine similarity scoring, top-k ranking, and minimum similarity cutoffs for explicit no-answer behavior.
- Understand citation provenance (`doc_id`, `doc_version`, `chunk_id`, `source_uri`, `score`) required by downstream LLM inference (`B-07`).
- Understand re-indexing semantics (atomic replace/delete of prior `doc_version` chunks) and failure isolation between raw S3 source objects and the derived search index.

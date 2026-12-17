# Retrieval Flow — Phase 07

1. **Query Validation & ACL Defaults:** Validate `tenant_id`, non-empty `query`, `top_k` (`1..20`), `min_similarity` (`0..1`), and `allowed_classifications` (default `["public", "internal"]`).
2. **Query Embedding & Filtered Scoring:** Embed query using the exact same vector projection space, filter index entries strictly by `tenant_id` AND `classification in allowed_classifications`.
3. **Threshold & Grounding:** Keep top-k entries scoring `>= min_similarity`. If empty, return `answered=false`, `no_answer_reason="NO_RELEVANT_CHUNKS"`, empty `hits`/`citations`. Otherwise format numbered `[doc_id@vX#cY]` `context_text` plus structured `citations`.

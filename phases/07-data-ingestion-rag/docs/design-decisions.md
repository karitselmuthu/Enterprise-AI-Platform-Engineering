# Design Decisions — Phase 07

1. **Dual-phase storage (`S3DocumentAdapter` before `VectorIndex`):** Raw documents persist before embedding/indexing runs so failed index writes can recover cleanly via `POST /documents/reindex` without re-uploading source files.
2. **Tenant + classification pre-filtering:** Tenant and classification ACL predicates are applied *before* top-k cosine ranking so restricted documents never leak even if their semantic similarity is high.
3. **Explicit `no_answer` contract:** Queries scoring below `min_similarity` return `answered=false` and empty context, preventing downstream Phase 08 LLM prompts from fabricating answers.

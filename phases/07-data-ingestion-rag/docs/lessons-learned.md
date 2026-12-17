# Lessons Learned — Phase 07

1. **Always check LocalStack OSS support before coupling vector search:** Discovering during Step 06 that Bedrock is absent in LocalStack Community and JVM OpenSearch is heavy on an 8 GB Mac shaped a clean dual-adapter design: S3/Logs in LocalStack + Terraform KMS/OpenSearch gated for AWS Sandbox + deterministic 64-dim cosine vector index locally.
2. **Persist raw documents before vector indexing:** Writing raw objects to `S3DocumentAdapter` first turned a mid-pipeline index outage from unrecoverable data loss into a single `POST /documents/reindex` recovery call.
3. **Deduplication must check *indexed* state, not just raw existence:** If an upload saves raw S3 state and then fails indexing (`503`), a retry with identical content should re-attempt indexing rather than returning `deduplicated=true` over an empty index.
4. **Filter tenant + classification *before* cosine ranking:** Pre-filtering candidates prevents high-similarity `restricted` or cross-tenant documents from ever appearing in ranked results or citations.

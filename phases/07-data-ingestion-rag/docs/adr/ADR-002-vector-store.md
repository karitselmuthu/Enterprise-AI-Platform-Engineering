# ADR-002: Local Cosine Vector Index & Bedrock/OpenSearch Sandbox Alignment

- **Status:** Accepted
- **Context:** The Phase 07 README lists `s3, opensearch, bedrock, logs` for LocalStack, yet LocalStack Community `3.8` lacks Bedrock embeddings and OpenSearch Serverless while JVM OpenSearch exceeds 8 GB Mac container budgets.
- **Decision:** Implement a thread-safe `DeterministicEmbedder` (64-dim unit-normalized token + bigram projection) and `InMemoryVectorIndex` (cosine search, atomic `doc_version` replacement, failure toggle) locally, reserve LocalStack for `s3,logs,iam`, and gate `aws_opensearch_domain` in Terraform behind `enable_aws_opensearch` for AWS Sandbox validation.
- **Trade-offs:** Local similarity captures lexical + n-gram overlap rather than transformer paraphrases; all vector contracts, ACL filtering, stale-version eviction, failure injection, and `B-07` Phase 08 handoff interfaces match production cleanly.

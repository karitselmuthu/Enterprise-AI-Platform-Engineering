# Known Limitations — Phase 07

1. **Lexical/n-gram feature hashing vs. transformer semantics:** `DeterministicEmbedder` uses L2-normalized unigram + bigram hashing (`64`-dim) rather than semantic transformer weights, so synonym-only paraphrases without shared root tokens require AWS Bedrock Titan Embeddings in Phase 08 / AWS Sandbox.
2. **Text formats supported (`txt`, `md`, `json`):** Binary `.pdf`/`.docx` extraction is intentionally excluded locally (`415 UNSUPPORTED_MEDIA_TYPE`) to avoid heavy C++/OCR runtime dependencies on 8 GB Macs.
3. **OpenSearch domain gated off locally:** `aws_opensearch_domain` in Terraform defaults `enable_aws_opensearch = false` until live AWS Sandbox execution.
4. **Offline Semgrep rule fetch:** `semgrep` inside the offline terminal sandbox exits `2` (`WARN`); full SAST executes in GitHub Actions CI.

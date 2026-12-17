# Technology Selection & LocalStack Verification (Step 06) — Phase 07

| Capability | Local Python / Docker (`port 8007`) | LocalStack (`localstack:3.8`) | AWS Sandbox Equivalent |
| :--- | :--- | :--- | :--- |
| **Raw Document Store** | `InMemoryS3Store` (`S3DocumentAdapter`) | **Supported (`s3`)** | Amazon S3 (versioned, SSE) |
| **Document Parsing** | Python UTF-8 + Markdown + JSON parser | Host / container Python | Lambda / ECS ingestion worker |
| **Embeddings** | Normalized 64-dim `DeterministicEmbedder` | **Not supported** (`bedrock` absent in OSS) | Amazon Bedrock (`titan-embed-text-v2`) |
| **Vector Index** | `InMemoryVectorIndex` (cosine + ACL filter) | **Partial / JVM heavy** (`opensearch` excluded on 8 GB Mac; AOSS absent in OSS) | Amazon OpenSearch Service / Serverless |
| **Telemetry** | Structured JSON logs (`platform_shared`) | **Supported (`logs`)** | Amazon CloudWatch Logs (`365d`) |

### Step 06 Conclusion
Out of `s3, opensearch, bedrock, logs` in the scaffold README, **only `s3` and `logs` (plus `iam`) run reliably in LocalStack Community on an 8 GB Mac**. `bedrock` is absent from LocalStack OSS and running OpenSearch JVM exceeds our lightweight memory budget (`<= 256m` app container). Local validation therefore pairs deterministic Python adapters with honest LocalStack `s3`/`logs`/`iam` Terraform/compose definitions, while gating `aws_opensearch_domain` behind `enable_aws_opensearch = false` for AWS Sandbox runs.

# Step 04 — Non-Functional Requirements (`15-ai-sdlc-integration`)

| ID | Category | Local Gate F Target | AWS Sandbox / Production Distinction |
| :--- | :--- | :--- | :--- |
| `NFR-15-001` | End-to-End Pipeline Latency | P95 full `triage -> sre` local execution `< 350 ms` | Cloud CodeBuild + live Bedrock inference latencies benchmarked separately |
| `NFR-15-002` | Determinism & Efficiency | `0` LLM repair calls spent on pure ordering/cycle/readiness corrections (`ordering.py` handles 100%) | Verified across randomized multi-dependency/cycle property tests (`300` trials) |
| `NFR-15-003` | Security & Privacy | `0` unredacted secrets, bearer tokens, or PII across traces, triage outputs, or sanitized release summaries | KMS CMK S3 artifacts + CodeBuild encrypted builds + IAM least privilege |
| `NFR-15-004` | Correlation & Auditability | `100%` of SDLC stages propagate identical `correlation_id` through Phases `01`–`14` | X-Ray + CloudWatch Logs (`365d` KMS retention) |
| `NFR-15-005` | Resource Budget (8 GB Mac) | Phase `15` container `<= 512 MB` RAM / `0.75` CPU; LocalStack `codebuild,s3,iam,logs` `<= 1024 MB` | ECS Fargate / CodeBuild compute scaling governed in Terraform |

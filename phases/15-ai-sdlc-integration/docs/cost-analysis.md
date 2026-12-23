# Cost Analysis — AI SDLC Platform Integration (`15-ai-sdlc-integration`)

> **Question answered:** What is the operational cost locally and in AWS?

- **Local Mock / LocalStack Footprint:** Runs in `<= 512 MB` RAM (`docker-compose.yaml`) at **\$0.00** (optional LocalStack container capped at `1024 MB` for `codebuild,s3,iam,logs`). Because live Ollama and live external LLM calls are deferred, evaluation and candidate build runs incur zero external inference spend during local platform validation.
- **Deterministic Efficiency:** `EvaluationGate` validates metric presence/range/thresholds in code before any promotion step; `ordering.py` removes LLM repair calls for pure ordering fixes; S3 `bucket_key_enabled = true` cuts AWS KMS key request charges by >90%.
- **Scoped Terraform Baseline (`infrastructure/terraform/main.tf`):** Rotating KMS CMK (~\$1.00/mo), versioned KMS-encrypted S3 bucket, scoped `365d` KMS logs, and on-demand `aws_codebuild_project` (`BUILD_GENERAL1_SMALL`, \$0 idle cost).

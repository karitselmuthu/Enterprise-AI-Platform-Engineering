# Cost Analysis — AI SDLC Application Integration (`15-ai-sdlc-integration`)

> **Question answered:** What is the operational cost locally and in AWS?

## 1. Local Footprint & Token Savings (`ordering.py`)

- **Local Execution Budget:** Runs in `< 512 MB` RAM / `0.75` CPU (`docker-compose.yaml`) at **\$0.00**.
- **Deterministic Ordering Token Elimination:** By owning ranking, readiness gating, cycle detection, and prerequisite inheritance in pure Python (`ordering.py`), pure ordering mistakes complete in `1` model pass (`0` LLM repair retries), saving ~50% of Work Intake token calls on ordering drafts.
- **Per-Pipeline Cost Attribution:** Under default Gate F validation (`balanced-std`), Phase `13` records ~80 inference tokens + tool compute attribution (`total_cost_usd > 0.0`, `estimated_cost_usd=0.000272` per draft) cleanly against `workload="ai-sdlc-gate-f"`.

## 2. Scoped Terraform / AWS Cost Posture (`infrastructure/terraform/main.tf`)

| AWS Resource | Hardening & Pricing Driver | Controls |
| :--- | :--- | :--- |
| `aws_kms_key.sdlc_cmk` | Rotating CMK (~\$1.00 / mo) | Shared across S3 artifacts, CloudWatch Logs, and CodeBuild |
| `aws_s3_bucket.sdlc_artifacts` | Versioning + SSE-KMS (`bucket_key_enabled = true`) | S3 Bucket Keys cut KMS `GenerateDataKey` request spend by >90% |
| `aws_cloudwatch_log_group.sdlc_logs` | `365d` KMS-encrypted retention | Scoped strictly to Gate F CodeBuild logs |
| `aws_codebuild_project.gate_f_build` | `BUILD_GENERAL1_SMALL` (per-minute build billing, \$0 idle) | Zero idle server cost; triggered on release/CI runs |

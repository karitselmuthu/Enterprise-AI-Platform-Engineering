# Step 06 — Technology Selection (`15-ai-sdlc-integration`)

- **Application Orchestration:** FastAPI service (`:8015`) delegating platform capabilities through `PlatformBridge` (which mounts Phase `14` `PlatformRuntime` covering Phases `01`–`13` in-process) paired with a pure-Python deterministic `ordering.py` + `triage_service.py` core.
- **Deterministic vs. Probabilistic Split:** All triage invariants (`cycles`, `reorder`, `apply`, readiness scoring, SHA-256 register hashing) run in deterministic Python code; model inference (`Phase 08`) handles natural-language proposals, architectural drafts, and code summaries.
- **Infrastructure & CI/CD Alignment:** Terraform + LocalStack (`codebuild,s3,iam,logs`) provision KMS-encrypted build logs, S3 SDLC artifact storage (versioned, SSE-KMS with bucket key, public block), least-privilege CodeBuild IAM role, and KMS-encrypted `aws_codebuild_project`.
- **Canonical Decision:** [ADR-001-sdlc-platform-bridge.md](adr/ADR-001-sdlc-platform-bridge.md).

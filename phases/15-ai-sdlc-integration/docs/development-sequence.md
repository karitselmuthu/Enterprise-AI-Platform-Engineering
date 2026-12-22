# Development Sequence (`15-ai-sdlc-integration`)

1. **Steps `01`–`08` (Architecture & Contracts):** Define Gate F problem statement, requirements (`FR-15-001`..`006`, `NFR-15-001`..`005`), ADR-001, Loop diagram (`ai-sdlc-flow.svg`), and module contracts.
2. **Step `09` (Application Build + Container/IaC Hardening):** Implement `settings.py`, `ordering.py`, `triage_service.py`, `platform_bridge.py`, `sdlc_orchestrator.py`, `models.py`, `router.py`, `main.py`, hardened `Dockerfile` & Terraform (`kms`, `s3`, `iam`, `cloudwatch`, `codebuild`), and `LOCAL_TESTING.md`.
3. **Steps `10`–`12` (Execution, Fixtures & Gate F Tests):** Build valid/invalid/edge/SRE fixtures and run `smoke-test.sh`, `validate.sh`, `tests/boundary` (`make test-boundary`), and CI image scans.
4. **Steps `13`–`15` (Failure Injection, Recovery & Closure):** Validate prompt injection in issues, register tampering, QA eval regression blocking release, FinOps budget block, SRE `--sre-review` recovery loop, cost/lessons docs, `phase-assessment.md`, and root platform ledgers.

# Step 01 — Business Problem & Gate F Scope (`15-ai-sdlc-integration`)

> **Question answered:** Why do we need Layer 15 (`Gate F` — AI SDLC Integration)?

## 1. Enterprise Problem Statement

Phases `01`–`14` deliver an integrated, secure, observable, resilient, and cost-attributed AI platform (`Gate E`). However, a platform alone does not ship software safely. Enterprises adopt AI-assisted software delivery workflows (`triage -> architect -> coder -> qa -> release -> sre`), where each autonomous agent stage introduces distinct risks:

1. **Non-deterministic prioritization & silent rule violations:** Allowing an LLM to rank issues, override prerequisites, promote vague/incomplete tickets, or spin on dependency cycles wastes repair tokens and corrupts downstream planning.
2. **Unprotected untrusted backlog content:** Issue CSVs/JSONs and SRE post-mortems come from external requesters and can carry prompt injections or PII that must never reach downstream models unguarded.
3. **Ungated autonomous deployment:** Generated code and prompt updates must pass automated QA evaluation (`11`), RBAC & egress redaction (`10`), FinOps budget checks (`13`), DR snapshots (`12`), and explicit human release approval (`09`) before promotion.
4. **Disconnected Operations-to-Planning feedback:** Production incidents (`sre`) often remain siloed from Work Intake (`triage`), causing incomplete follow-up items to slip into active execution without acceptance criteria.

## 2. Gate F Scope & Objectives

Phase 15 connects a real **6-stage closed-loop AI SDLC workload** directly onto the **Phases `01`–`14` platform**:

- **Work Intake (`triage`):** Deterministic `import` (SHA-256 register) -> fixed-rule `readiness` -> model proposals normalized by **code-owned `ordering.py`** (rank `1..N`, readiness gate, cycle detection, topological dependency ordering) -> `scope` (`Ready` + `Start now` only).
- **Engineering Execution (`architect` -> `coder` -> `qa` -> `release`):** Grounded RAG (`07`), routed inference with fallback (`08`), bounded tool execution & approval gates (`09`), policy & sanitization (`10`), trace redaction & evaluation regression gates (`11`), checkpointed workflow & idempotent events (`03`, `05`), DR backup (`12`), and FinOps cost/budget control (`13`).
- **Closed-Loop Operations (`sre` -> `triage --sre-review`):** SRE incident reviews emit idempotent follow-up tasks back into `triage` without acceptance criteria, proving the platform holds them at `Needs detail first` until testable acceptance criteria are authored.

## 3. Environment & Out-of-Scope Boundaries

- **Local CI / `tests/`:** Runs the full Gate F SDLC workflow in-process over `PlatformRuntime` (`01`–`14`) using `< 512 MB` RAM.
- **LocalStack (`codebuild,s3,iam,logs`) & AWS Sandbox:** Validates CodeBuild project hardening, KMS-encrypted artifacts, and scoped IAM roles; live LLM providers and CodeBuild cloud runners remain external/AWS Sandbox targets.
- **Out of Scope:** Phase `16` (`16-e2e-failure-resilience`) cross-region chaos drills and Phase `17` (`17-production-readiness-review`) final production readiness sign-off.

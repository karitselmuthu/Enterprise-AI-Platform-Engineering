# Step 01 — Business Problem & Scope (`15-ai-sdlc-integration` — Platform Side)

> **Question answered:** Why do we need Layer 15 (`Gate F` — AI SDLC Platform Integration)?

## 1. Enterprise Problem & Scope Boundary

Phases `01`–`14` provide core ingress, compute, workflow orchestration, durable state, messaging, caching, RAG, model routing, agent tools, security guardrails, observability, DR, and FinOps (`Gate E`). Phase `15` adds the **platform-side AI SDLC delivery layer** so software & prompt/model candidates can be:

1. **Received with strict schemas & deduplication** (`candidate_id`, `prompt_version`, `model_version`, `idempotency_key`),
2. **Built & stored immutably** (LocalStack `CodeBuild`, `S3` SHA-256 artifact manifests, `IAM`, `Logs`),
3. **Evaluated against explicit release thresholds** (pass, fail, missing metric, malformed result, boundary thresholds),
4. **Promoted or rolled back safely** (no promotion without passing evaluation; failed promotions restore the previous known-good version cleanly), alongside the closed-loop Work Intake (`triage` + `ordering.py`) -> `sre` orchestration routes.

## 2. Explicit Deferral & Validation Label

- **Scope label:** **Mock / local platform validation** (synthetic candidate payloads, mock model/provider evaluation inputs, and LocalStack `codebuild,s3,iam,logs` adapters).
- **Deferred externally:** Live AI SDLC application runtime and live Ollama model evaluation are deferred and will plug directly into [contracts.py](../src/application/contracts.py) once available.
- **No external runtime dependency:** Every Phase `15` endpoint and test operates standalone over Phases `01`–`14` with synthetic candidates.

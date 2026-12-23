# Architecture — AI SDLC Platform Integration (`Gate F`)

> **Question answered:** How does the platform-side candidate pipeline and closed-loop AI SDLC architecture operate?

![AI SDLC Closed-Loop Operating Architecture](diagrams/ai-sdlc-flow.svg)

*Source: [ai-sdlc-flow.html](diagrams/ai-sdlc-flow.html)*

## 1. Platform-Side Candidate Delivery Flow (`contracts.py` -> `pipeline.py`)

`receive candidate -> build (CodeBuild/mock) -> store immutable SHA-256 artifact manifest (S3/mock) -> evaluate metrics -> approve/reject -> promote/rollback`

1. **Ingress & State Machine (`contracts.py`, `state.py`):** Validates `CandidateSubmissionRequest`, assigns `run_id` & `correlation_id`, rejects duplicate `candidate_id` / `idempotency_key` (`409`), and enforces strict run transitions (`submitted -> building -> evaluating -> approved/rejected -> promoted -> rolled_back | failed`). Promotion cannot bypass `approved`.
2. **LocalStack / Platform Adapter (`handlers/localstack_clients.py`) & Immutable Artifacts (`artifacts.py`):** Triggers local or LocalStack `CodeBuild`, writes immutable `ArtifactManifest` objects to `S3` (`sha256_checksum`, `s3_uri`, `evaluation_evidence_uri`), validates SHA-256 integrity on read-back, and emits structured `run_id`/`reason_code` logs.
3. **Evaluation Gate (`evaluation.py`):** Evaluates metrics against explicit thresholds (`eval_score >= 0.70`, `groundedness >= 0.75`, `latency_ms <= 350.0`), catching missing metrics (`EVAL_MISSING_METRIC`), malformed outputs (`EVAL_MALFORMED_RESULT`), boundary passes/fails, and blocking unapproved candidates.
4. **Promotion & Rollback (`promotion.py`, `rollback.py`):** Promotes only `approved` candidates with explicit approver attribution; if promotion fails, automatically restores `active_version` to the previous known-good candidate and records an auditable `PromotionRecord`.

## 2. Closed-Loop Agentic SDLC Stages Over Phases `01`–`14`

Complementing the candidate pipeline, `SdlcOrchestrator` connects **Work Intake (`triage` + `ordering.py`) -> `architect` (`07/08`) -> `coder` (`09`) -> `qa` (`10/11/13`) -> `release` (`03/05/12`) -> `sre` (`--sre-review`)** over `PlatformBridge` (`Phases 01–14`). Live AI SDLC app and Ollama evaluation remain deferred (`mock/local platform validation`).

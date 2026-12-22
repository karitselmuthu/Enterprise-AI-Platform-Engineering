# Architecture — AI SDLC Application Integration (`Gate F`)

> **Question answered:** How does the integrated AI SDLC closed loop operate across Phases `01`–`14`?

![AI SDLC Closed-Loop Operating Architecture](diagrams/ai-sdlc-flow.svg)

*Source: [ai-sdlc-flow.html](diagrams/ai-sdlc-flow.html)*

## 6-Station Closed Loop Over the Phases `01`–`14` Hub

1. **Triage (`import -> readiness -> ordering.py -> scope`):** Authenticates requester via Phase `01`, screens untrusted issue payloads with Phase `10` input guardrails, hashes the imported register (`SHA-256`), scores fixed readiness rules, applies code-owned `ordering.py` (cycle detection + topological dependency ranking + `## Corrections made by code`), and persists state (`04`) & cache (`06`).
2. **Architect (`07 RAG · 08 Spec`):** Retrieves grounded architecture/SLA policies from Phase `07` and generates design briefs via Phase `08`.
3. **Coder (`08 Inf · 09 Tools`):** Drafts implementation patches through Phase `08` (with deterministic fallback) and executes bounded tool actions via Phase `09`.
4. **QA Gate (`10 Guard · 11 Eval` — Focal Release Gate):** Runs egress PII/secret sanitization (`10`), redacted correlated tracing (`11`), and quality evaluation (`eval_score >= min_eval_score`). Any `regression_detected=true` or policy denial blocks promotion.
5. **Release (`03/05 · 12 DR · 13 FinOps`):** Enforces Phase `13` FinOps budget cap, optional human-in-the-loop approval (`09`), checkpointed release workflow (`03`), idempotent `release.promoted` event (`05`), and verified backup snapshot (`12`).
6. **SRE Review (`incident_review -> --sre-review`):** Captures operational failures (`08`/`11`/`12`), publishes an idempotent `sre.followup.created` event (`05`), and feeds follow-up actions back into `triage` without acceptance criteria—keeping them gated at `Needs detail first` until refined.

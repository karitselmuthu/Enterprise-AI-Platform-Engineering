# ADR-001: Compose AI SDLC Stages Over `PlatformRuntime` (`Phase 14`) With Code-Owned Triage Ordering

- **Status:** Accepted
- **Context:** Phase 15 (`Gate F`) must prove that a multi-agent AI SDLC pipeline (`triage -> architect -> coder -> qa -> release -> sre`) operates safely over the complete `01`–`14` enterprise AI platform without duplicating platform business logic or paying extra LLM repair calls for graph/ordering invariants.
- **Decision:**
  1. Reuse Phase `14`'s `PlatformRuntime` (`01`–`13` FastAPI clients) via a thin `PlatformBridge` adapter rather than building custom stubs for auth, RAG, routing, guardrails, telemetry, DR, or FinOps.
  2. Implement `ordering.py` (`cycles`, `reorder`, `apply`) as pure deterministic Python enforcing readiness rules, Kahn's cycle detection, and topological dependency ranking, outputting every correction under `## Corrections made by code`.
  3. Wire SRE incident follow-ups (`incident-review.md`) back into `triage` with empty acceptance criteria so `readiness` and `ordering.py` enforce the real Ops-to-Planning gate.
- **Consequences:** Single-command local Gate F verification completes in sub-second latency on an 8 GB Mac while exercising every real cross-layer guardrail, telemetry, DR, and FinOps contract.

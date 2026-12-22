# Design Decisions — AI SDLC Application Integration (`15-ai-sdlc-integration`)

> **Question answered:** Why was this architecture selected?

1. **Code-Owned Triage Ordering Over LLM Re-Prompting:** Deterministic ranking, readiness gating, Kahn's cycle detection, and prerequisite urgency rules live in `src/application/ordering.py` so pure ordering errors never consume extra LLM repair passes ([ADR-001](adr/ADR-001-sdlc-platform-bridge.md)).
2. **Platform Composition Over Duplication:** `PlatformBridge` consumes Phase `14`'s `PlatformRuntime` (`01`–`13`) rather than mocking separate auth, RAG, routing, guardrails, telemetry, DR, or FinOps logic ([technology-selection.md](technology-selection.md)).
3. **Closed-Loop Ops-to-Intake Governance:** SRE incident follow-ups (`--sre-review`) re-enter `triage` with empty acceptance criteria so `readiness` and `ordering.py` block unverified operational items from `approved-scope.md` until acceptance criteria are authored.

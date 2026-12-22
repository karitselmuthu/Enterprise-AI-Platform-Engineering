# Step 02 — Learning Objectives (`15-ai-sdlc-integration`)

1. **Deterministic Code Ownership Around Probabilistic Agents (`ordering.py`):** Separate model judgment (rationale, initial proposal, PO questions) from invariants enforced strictly in code (readiness gates, dependency ordering, Kahn's cycle detection, rank continuity, tamper hashing).
2. **Closed-Loop Agentic SDLC Orchestration:** Connect Work Intake (`triage`), Design (`architect`), Build (`coder`), Verification (`qa`), Promotion (`release`), and Operations (`sre`) across a unified AI platform (`01`–`14`).
3. **Gate F Promotion Contracts:** Enforce quantitative LLMOps quality scores (`Phase 11`), security/guardrail pass verdicts (`Phase 10`), FinOps budget bounds (`Phase 13`), DR checkpointing (`Phase 12`), and human-in-the-loop release approval (`Phase 09`).
4. **Operations-to-Planning Feedback Loops:** Demonstrate how `sre` incident follow-up actions re-enter `triage --sre-review` with missing acceptance criteria and safely stay gated out of `approved-scope.md`.
5. **Zero-Duplication Platform Consumption:** Consume `PlatformRuntime` (`Phase 14`) and `01`–`13` services cleanly via contracts instead of cloning auth, RAG, inference, telemetry, or FinOps logic into the application layer.

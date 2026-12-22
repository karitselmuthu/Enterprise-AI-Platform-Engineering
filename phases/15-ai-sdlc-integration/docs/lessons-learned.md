# Lessons Learned — AI SDLC Application Integration (`15-ai-sdlc-integration`)

> **Question answered:** What did practical Gate F implementation teach us?

1. **Enforce Deterministic Invariants in Code, Not Prompt Retries:** Moving Work Intake rank numbering, readiness gates, cycle detection (`cycles`), and prerequisite inheritance (`reorder`) into `ordering.py` removes non-determinism and eliminates LLM repair passes when only table order/ranks were wrong.
2. **Guard Empty Tables & Multi-Prerequisite Chains Explicitly:** Early review caught two real edge cases in table normalization: `ordering.reorder([], ...)` must return `(None, [])` before `apply()` indexes `table[0]`, and computing the worst prerequisite tier once avoids duplicate downgrade notes.
3. **Contract Alignment Across Phases Matters:** Phase `01` `/api/v1/requests/validate` expects role-permitted categories (`knowledge-query` for `analyst`), Phase `05` strictly enumerates `EventType` (`workflow.task.dispatched`, `notification.dispatch`), Phase `13` evaluates budgets via `GET /finops/budgets/{tenant_id}`, and Phase `11` returns `{"count": N, "traces": [...]}`. Testing live against the real `01`–`14` apps surfaced and resolved every mismatch cleanly.
4. **Closed-Loop Ops -> Planning Prevents Half-Baked Work:** Routing SRE incident follow-ups (`--sre-review`) into `triage` without acceptance criteria ensures `readiness` + `ordering.py` keep them at `Needs detail first` until product/engineering defines testable acceptance criteria.

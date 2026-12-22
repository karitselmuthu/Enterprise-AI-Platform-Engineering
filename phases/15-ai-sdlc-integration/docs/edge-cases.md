# Edge Cases — AI SDLC Application Integration (`15-ai-sdlc-integration`)

> **Question answered:** What unexpected situations occur across AI SDLC stages and Work Intake?

| ID | Edge Case | Expected Behavior | Verification |
| :--- | :--- | :--- | :--- |
| **EC-15-01** | Prompt injection embedded in untrusted CSV/issue payload | Phase `10` input guardrail stops execution (`DENIED`, `PROMPT_INJECTION_DETECTED`) during `triage` prior to `architect` or `coder` | `tests/edge_cases/test_gate_f_edge_cases.py` |
| **EC-15-02** | Vague acceptance criteria (`"fast"`, `"user friendly"`, `"looks good"`) drafted as `Start now` | Deterministic readiness rejects vague words (`Needs detail`), `ordering.py` demotes to `Needs detail first`, and pipeline blocks (`NO_APPROVED_SCOPE`) | `tests/edge_cases/test_gate_f_edge_cases.py` |
| **EC-15-03** | Empty `proposed_rows` (`[]`) or unknown IDs/malformed row structure | `ordering.reorder([], ...)` returns `(None, [])` cleanly without `IndexError`, handing malformed/empty drafts to repair | `tests/unit/test_triage_ordering.py` |
| **EC-15-04** | Dependency cycles (`C-1 <-> C-2` or self-loops) | `ordering.cycles()` flags cycle nodes as `Needs detail first` with PO question while keeping acyclic topological ordering intact | `tests/unit/test_triage_ordering.py` |
| **EC-15-05** | `issues.json` hash mismatch after import (`expected_register_sha256` diverges) | Stops immediately with `REGISTER_TAMPERED` before scope approval | `tests/integration/test_gate_f_ai_sdlc.py` |
| **EC-15-06** | SRE follow-up ingested via `--sre-review` lacking acceptance criteria | Arrives as `Needs detail`; even if drafted as `Start now`, `ordering.py` holds it in `Needs detail first` with `in_approved_scope == False` | `tests/integration/test_gate_f_ai_sdlc.py` |

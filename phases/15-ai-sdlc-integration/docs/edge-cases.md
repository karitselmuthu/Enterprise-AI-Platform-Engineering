# Edge Cases — AI SDLC Platform Integration (`15-ai-sdlc-integration`)

> **Question answered:** What unexpected situations occur across candidate runs and Work Intake?

| ID | Edge Case | Expected Behavior | Verification |
| :--- | :--- | :--- | :--- |
| **EC-15-01** | Missing evaluation metric or empty metrics dict | Evaluation gate rejects with `EVAL_MISSING_METRIC`; run transitions to `rejected` and blocks promotion | `tests/negative/test_candidate_eval_and_duplicates.py` |
| **EC-15-02** | Malformed evaluation metrics (non-numeric, boolean, negative latency, out-of-range score) | Evaluation gate emits `decision="ERROR"`, `EVAL_MALFORMED_RESULT`; candidate blocked | `tests/unit/test_pipeline.py` |
| **EC-15-03** | Boundary metric values (`eval_score == 0.70` vs. `0.699`) | `0.70` passes (`EVAL_PASSED`); `0.699` fails (`EVAL_THRESHOLD_FAILED`) | `tests/unit/test_pipeline.py`, `tests/edge_cases/test_candidate_edge_cases.py` |
| **EC-15-04** | Duplicate `candidate_id` or duplicate `idempotency_key` | `CandidateStateStore` raises `DuplicateCandidateError` -> HTTP `409 DUPLICATE_CANDIDATE` | `tests/unit/test_state.py`, `tests/negative/test_candidate_eval_and_duplicates.py` |
| **EC-15-05** | Malformed artifact payload or immutable manifest checksum overwrite | `MalformedArtifactError` / `ImmutableArtifactError` halts before evaluation (`MALFORMED_ARTIFACT`) | `tests/edge_cases/test_candidate_edge_cases.py` |
| **EC-15-06** | Untrusted backlog prompt injection & SRE follow-up lacking acceptance criteria | Phase `10` blocks injection (`PROMPT_INJECTION_DETECTED`); `ordering.py` holds SRE follow-up at `Needs detail first` | `tests/edge_cases/test_gate_f_edge_cases.py`, `tests/integration/test_gate_f_ai_sdlc.py` |

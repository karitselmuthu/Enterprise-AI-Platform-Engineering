# Test Results — `15-ai-sdlc-integration` (`Gate F` — Mock / Local Platform Validation)

> **Question answered:** What evidence proves Phase 15 works locally?  
> **Scope Disclaimer:** All results below represent **mock / local platform validation** using synthetic candidate fixtures and LocalStack/in-memory adapters; live AI SDLC application and live Ollama evaluation remain deferred.

## 1. Phase 15 Suite (`./phases/15-ai-sdlc-integration/scripts/validate.sh`)

- **Lint (`ruff`):** Clean (`0` errors across `src/` and `tests/`).
- **Pytest Outcome:** **`29 passed`** (`7.37s`), **`94%` statement coverage** (`1219` statements, `77` missed) — see `junit.xml` and `coverage.xml`.

| Category | Test Files | Outcome | Scope Verified |
| :--- | :--- | :---: | :--- |
| Unit | `test_smoke.py`, `test_state.py`, `test_pipeline.py`, `test_triage_ordering.py` | **PASSED** (`11`) | Config loading, valid/invalid state transitions, duplicate requests, candidate pipeline, `EvaluationGate` pass/fail/missing/malformed/boundary, `ordering.py` invariants (`300` random trials) |
| Integration | `test_candidate_lifecycle.py`, `test_gate_f_ai_sdlc.py` | **PASSED** (`4`) | Candidate build -> SHA-256 manifest -> eval -> promote flow, LocalStack S3 `boto3` roundtrip, closed-loop `triage..sre`, approval pause, `--sre-review`, tampered hash |
| Negative | `test_candidate_eval_and_duplicates.py`, `test_gate_f_denials.py` | **PASSED** (`2`) | Threshold/missing eval blocks promotion (`409`), duplicate candidate/idempotency key (`409`), invalid JWT & FinOps `EXCEEDED` blocks |
| Edge Cases | `test_candidate_edge_cases.py`, `test_gate_f_edge_cases.py` | **PASSED** (`3`) | Malformed artifact, immutable checksum overwrite block, exact boundary metrics (`0.70`/`0.75`/`350ms`), prompt injection & vague acceptance blocks |
| Failure Injection | `test_candidate_faults.py`, `test_gate_f_faults.py` | **PASSED** (`2`) | Build timeout (`TIMED_OUT`), unavailable S3 storage (`STORAGE_UNAVAILABLE`), rollback failure (`422 ROLLBACK_FAILED`), eval/model/policy outages |
| Failover | `test_candidate_failover.py`, `test_gate_f_failover.py` | **PASSED** (`2`) | Promotion failure auto-rollback (`PROMOTION_FAILED_ROLLED_BACK`) & DR secondary failover (`us-west-2`) |
| Recovery | `test_candidate_recovery.py`, `test_gate_f_recovery.py` | **PASSED** (`2`) | Recovering `v1.5` after `v1.6` failed promotion, manual rollback to `cand-baseline-v1.0.0`, clearing multi-layer toggles |
| Performance | `test_gate_f_latency.py` | **PASSED** (`1`) | End-to-end Gate F P95 latency `< 350.0 ms` |
| Security | `test_candidate_access_and_logs.py`, `test_gate_f_privacy.py` | **PASSED** (`2`) | IAM/S3 `ACCESS_DENIED` enforcement with structured `run_id` / `correlation_id` / `reason_code` logs, JWT & email PII redaction |

## 2. Boundary Regression (`uv run pytest tests/boundary -v`)

- **`16 passed`** (`2.82s`): all `B-01..B-12` boundary tests and `Gates A–D` pass cleanly.

## 3. DevSecOps Scan (`./scripts/devsecops-scan.sh --phase 15-ai-sdlc-integration`)

- **SAST (`ruff`):** PASS (`0` lint errors)
- **Secrets (`gitleaks`):** PASS (`0` leaks)
- **SCA (`trivy fs`):** OK (`CRITICAL=0 HIGH=0 MEDIUM=0`)
- **Container / IaC (`trivy config`):** OK (`CRITICAL=0 HIGH=0 MEDIUM=0`)
- **Container / IaC (`checkov`):** OK (`passed=38 failed=0`)

# Test Results — `15-ai-sdlc-integration` (`Gate F`)

> **Question answered:** What evidence proves Gate F works?

## 1. Phase 15 Suite (`./phases/15-ai-sdlc-integration/scripts/validate.sh`)

- **Lint (`ruff`):** Clean across `phases/15-ai-sdlc-integration/src` and `phases/15-ai-sdlc-integration/tests`.
- **Pytest Outcome:** **`15 passed`** (`5.48s`), **`93%` statement coverage** (`713` statements, `48` missed) — see `junit.xml` and `coverage.xml`.

| Category | Test File | Outcome | Scope Verified |
| :--- | :--- | :---: | :--- |
| Unit | `tests/unit/test_smoke.py` | **PASSED** (`1`) | Phase settings (`15-ai-sdlc-integration`) |
| Unit | `tests/unit/test_triage_ordering.py` | **PASSED** (`5`) | Config bounds, empty-table/unjudgeable guard, duplicates/cycles/urgency inheritance, `300`-trial property test, SHA-256 register tamper detection |
| Integration | `tests/integration/test_gate_f_ai_sdlc.py` | **PASSED** (`2`) | Full `triage -> architect -> coder -> qa -> release -> sre` closed loop, approval pause (`AWAITING_APPROVAL`), `--sre-review` loop, tampered triage hash (`REGISTER_TAMPERED`) |
| Negative | `tests/negative/test_gate_f_denials.py` | **PASSED** (`1`) | Invalid JWT ingress denial & FinOps `EXCEEDED` budget blocking release |
| Edge Cases | `tests/edge_cases/test_gate_f_edge_cases.py` | **PASSED** (`1`) | Prompt injection in untrusted backlog (`PROMPT_INJECTION_DETECTED`) & vague acceptance criteria blocked from `approved_scope` |
| Failure Injection | `tests/failure_injection/test_gate_f_faults.py` | **PASSED** (`1`) | Forced QA eval regression (`QA_EVAL_REGRESSION_BLOCKED`), total Phase `08` outage (`PROVIDER_UNAVAILABLE`), Phase `10` policy outage (`POLICY_ENGINE_UNAVAILABLE`) |
| Failover | `tests/failover/test_gate_f_failover.py` | **PASSED** (`1`) | Continuity on secondary DR region (`us-west-2`) during exporter outage (`11`) |
| Recovery | `tests/recovery/test_gate_f_recovery.py` | **PASSED** (`1`) | Clearing `eval`, `08`, and `12` restores `"ready"`, `us-east-1`, and `"PROMOTED"` |
| Performance | `tests/performance/test_gate_f_latency.py` | **PASSED** (`1`) | Local Gate F P95 latency `< 350.0 ms` (`NFR-15-001`) |
| Security | `tests/security/test_gate_f_privacy.py` | **PASSED** (`1`) | Release summary PII (`[REDACTED_EMAIL]`) and trace bearer credentials (`[REDACTED]`) scrubbed |

## 2. Boundary & Gate Regression (`uv run pytest tests/boundary -v`)

- **`16 passed`** (`1.03s`): all `B-01..B-12` boundary tests and `Gates A–D` remain green.

## 3. DevSecOps Scan (`./scripts/devsecops-scan.sh --phase 15-ai-sdlc-integration`)

- **SAST (`ruff`):** PASS (`0` lint errors)
- **Secrets (`gitleaks`):** PASS (`0` leaks)
- **SCA (`trivy fs`):** OK (`CRITICAL=0 HIGH=0 MEDIUM=0`)
- **Container / IaC (`trivy config`):** OK (`CRITICAL=0 HIGH=0 MEDIUM=0`)
- **Container / IaC (`checkov`):** OK (`passed=38 failed=0`)
- **Semgrep:** WARN (`offline rule fetch or config issue` in sandboxed CLI; online scan runs in CI)

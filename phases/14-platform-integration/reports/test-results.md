# Test Results — `14-platform-integration` (`Gate E`)

> **Question answered:** What evidence proves the implementation works?

## 1. Phase 14 Suite (`./phases/14-platform-integration/scripts/validate.sh`)

- **Lint (`ruff`):** Clean across `phases/14-platform-integration/src` and `phases/14-platform-integration/tests`.
- **Pytest Outcome:** **`11 passed`** (`4.48s`), **`95%` statement coverage** (`327` statements, `15` missed) — see `junit.xml` and `coverage.xml`.

| Category | Test File | Outcome | Scope Verified |
| :--- | :--- | :---: | :--- |
| Unit | `tests/unit/test_smoke.py` | **PASSED** (`1`) | Phase settings loading (`14-platform-integration`) |
| Unit | `tests/unit/test_settings_and_loader.py` | **PASSED** (`2`) | Config validation fail-fast & isolated module loading across adjacent phases |
| Integration | `tests/integration/test_gate_e_full_platform.py` | **PASSED** (`1`) | Full `01`–`13` correlated Gate E flow completion, RAG grounding, FinOps, telemetry |
| Negative | `tests/negative/test_gate_e_denials.py` | **PASSED** (`1`) | Invalid JWT (`INGRESS_UNAUTHORIZED`) & disallowed tool short-circuit before AI/state path |
| Edge Cases | `tests/edge_cases/test_gate_e_edge_cases.py` | **PASSED** (`1`) | Obfuscated prompt injection blocked before Phase `02–09` |
| Failure Injection | `tests/failure_injection/test_cross_boundary_faults.py` | **PASSED** (`1`) | Total Phase `08` model outage (`PROVIDER_UNAVAILABLE`) & Phase `10` policy outage (`POLICY_ENGINE_UNAVAILABLE`) |
| Failover | `tests/failover/test_gate_e_failover.py` | **PASSED** (`1`) | Phase `12` primary region failover (`us-west-2`) & Phase `11` exporter outage continuity |
| Recovery | `tests/recovery/test_gate_e_recovery.py` | **PASSED** (`1`) | Recovering Phase `08` (`fault_mode="ok"`) & Phase `12` (`snap-0001` / `us-east-1`) restores clean execution |
| Performance | `tests/performance/test_gate_e_latency.py` | **PASSED** (`1`) | Local Gate E end-to-end P95 latency `< 250.0 ms` (`NFR-14-001`) |
| Security | `tests/security/test_gate_e_privacy.py` | **PASSED** (`1`) | Bearer JWTs and email PII redacted across telemetry traces and `sanitized_output` |

## 2. Boundary & Gate Regression Suite (`uv run pytest tests/boundary -v`)

- **`16 passed`** (`0.98s`): all `B-01..B-12` boundary tests and `Gates A–D` remain green alongside Gate E.

## 3. DevSecOps Scan (`./scripts/devsecops-scan.sh --phase 14-platform-integration`)

- **SAST (`ruff`):** PASS (0 errors)
- **Secrets (`gitleaks`):** PASS (0 leaks)
- **SCA (`trivy fs`):** OK (`CRITICAL=0 HIGH=0 MEDIUM=0`)
- **Container / IaC (`trivy config`):** OK (`CRITICAL=0 HIGH=0 MEDIUM=0`)
- **Container / IaC (`checkov`):** OK (`passed=25 failed=0`)
- **Semgrep:** WARN (`offline rule fetch or config issue` in sandboxed CLI)

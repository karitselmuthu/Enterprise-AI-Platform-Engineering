# Local Testing Guide — Phase 17 (`17-production-readiness-review`)

## 1. Safe Swagger & Endpoint Execution Order (`:8017`)

1. `GET /health` — Read-only liveness check (`{"status": "healthy", "phase": "17-production-readiness-review"}`).
2. `GET /ready` — Read-only readiness check reporting tracked risk count and `$15.0` budget cap.
3. `GET /prr/inventory` — Read-only scan across built Phases `01–16` (`README.md`, `LOCAL_TESTING.md`, `Dockerfile`, `recovery-runbook.md`, and `phase-assessment.md`).
4. `GET /prr/risks` — Read-only list of open platform risks (`PRR-01..03`).
5. `POST /prr/evaluate` — Evaluates all five Enterprise PRR pillars and emits sanitized CloudWatch audit logs & readiness metrics (`CONDITIONAL_APPROVAL` for `sandbox`, `BLOCKED` for unmitigated `production` or open findings).
6. `POST /prr/signoff` — **(STATE-MUTATING)** Records operator sign-off (`caller_role="prr-approver"`); rejects `BLOCKED` reviews with `409 SIGNOFF_BLOCKED`.
7. `POST /prr/risks/{risk_id}/waive` — **(STATE-MUTATING)** Waives non-blocking risks or requires `allow_critical_override=true` for `CRITICAL` production blockers.
8. `POST /prr/faults/toggle` — **(STATE-MUTATING FAULT INJECTION)** Test-config-gated fault toggle (`cloudwatch`, `iam_denied`, `budgets`, `unclean_sandbox`). Reset `fault_active: false` afterward.
9. `GET /prr/audit/logs` — Read-only inspection of buffered PRR CloudWatch logs and metrics.

## 2. Exact Execution & Validation Commands

```bash
# Start local FastAPI server (Swagger UI: http://127.0.0.1:8017/docs)
./phases/17-production-readiness-review/scripts/run-local.sh

# Evaluate sandbox readiness
curl -sS -X POST http://127.0.0.1:8017/prr/evaluate \
  -H "Content-Type: application/json" \
  -d @phases/17-production-readiness-review/fixtures/valid/prr-sandbox.json | jq

# Run smoke test, full test suite, and DevSecOps scan
./phases/17-production-readiness-review/scripts/smoke-test.sh
./phases/17-production-readiness-review/scripts/validate.sh
./scripts/devsecops-scan.sh --phase 17-production-readiness-review
```

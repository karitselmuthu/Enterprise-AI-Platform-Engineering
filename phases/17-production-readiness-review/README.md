# Phase 17: Enterprise Architecture and Production-Readiness Review

> **Scope:** Deferred (Post Phases 01–13)  
> **Guiding principle:** Conduct final architecture, security, FinOps, and operational readiness sign-off.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/17-production-readiness-review`
- **LocalStack Services:** `cloudwatch,iam,budgets,logs`
- **Run unit tests:** `make test-unit PHASE=17-production-readiness-review`
- **Validate phase:** `make phase-validate PHASE=17-production-readiness-review`
- **Cleanup:** `make phase-destroy PHASE=17-production-readiness-review`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

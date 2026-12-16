# Phase 10: Security, AI Governance and Runtime Guardrails

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enforce permissions, data protection, input/output safety and policy compliance.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/10-security-governance`
- **LocalStack Services:** `iam,kms,secretsmanager,logs`
- **Run unit tests:** `make test-unit PHASE=10-security-governance`
- **Validate phase:** `make phase-validate PHASE=10-security-governance`
- **Cleanup:** `make phase-destroy PHASE=10-security-governance`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

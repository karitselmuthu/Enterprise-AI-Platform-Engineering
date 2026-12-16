# Phase 10: Security & Governance

IAM least privilege, PII redaction, guardrails, secrets, and audit trails.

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

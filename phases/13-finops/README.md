# Phase 13: FinOps and Cost Optimization

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Measure, attribute, control and optimize infrastructure and AI consumption costs.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/13-finops`
- **LocalStack Services:** `ce,budgets,cloudwatch,logs`
- **Run unit tests:** `make test-unit PHASE=13-finops`
- **Validate phase:** `make phase-validate PHASE=13-finops`
- **Cleanup:** `make phase-destroy PHASE=13-finops`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

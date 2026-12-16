# Phase 04: State and Agent Memory Management

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Maintain durable state, contextual memory, privacy, retention and consistency.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/04-state-agent-memory`
- **LocalStack Services:** `dynamodb,rds,logs`
- **Run unit tests:** `make test-unit PHASE=04-state-agent-memory`
- **Validate phase:** `make phase-validate PHASE=04-state-agent-memory`
- **Cleanup:** `make phase-destroy PHASE=04-state-agent-memory`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

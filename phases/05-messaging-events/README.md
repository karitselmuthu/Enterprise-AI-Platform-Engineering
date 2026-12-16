# Phase 05: Messaging and Event Processing

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enable asynchronous communication while preventing duplicate business outcomes.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/05-messaging-events`
- **LocalStack Services:** `sqs,sns,events,logs`
- **Run unit tests:** `make test-unit PHASE=05-messaging-events`
- **Validate phase:** `make phase-validate PHASE=05-messaging-events`
- **Cleanup:** `make phase-destroy PHASE=05-messaging-events`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

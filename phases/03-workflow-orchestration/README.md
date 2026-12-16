# Phase 03: Workflow Orchestration

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enable controlled execution, retries, checkpoints, pause and resume.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/03-workflow-orchestration`
- **LocalStack Services:** `stepfunctions,lambda,logs`
- **Run unit tests:** `make test-unit PHASE=03-workflow-orchestration`
- **Validate phase:** `make phase-validate PHASE=03-workflow-orchestration`
- **Cleanup:** `make phase-destroy PHASE=03-workflow-orchestration`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

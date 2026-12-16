# Phase 02: Compute and Runtime

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Build independently deployable, scalable and recoverable workloads.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/02-compute-runtime`
- **LocalStack Services:** `lambda,ecs,ecr,logs`
- **Run unit tests:** `make test-unit PHASE=02-compute-runtime`
- **Validate phase:** `make phase-validate PHASE=02-compute-runtime`
- **Cleanup:** `make phase-destroy PHASE=02-compute-runtime`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

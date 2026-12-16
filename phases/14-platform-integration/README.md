# Phase 14: Cross-layer Platform Integration

> **Scope:** Deferred (Post Phases 01–13)  
> **Guiding principle:** Integrate validated independent layers into a unified cross-layer platform flow.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/14-platform-integration`
- **LocalStack Services:** `apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`
- **Run unit tests:** `make test-unit PHASE=14-platform-integration`
- **Validate phase:** `make phase-validate PHASE=14-platform-integration`
- **Cleanup:** `make phase-destroy PHASE=14-platform-integration`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

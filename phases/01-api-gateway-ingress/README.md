# Phase 01: API Gateway and Ingress

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Manage authentication, request validation, throttling and API access independently of model routing.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/01-api-gateway-ingress`
- **LocalStack Services:** `apigateway,lambda,iam,logs`
- **Run unit tests:** `make test-unit PHASE=01-api-gateway-ingress`
- **Validate phase:** `make phase-validate PHASE=01-api-gateway-ingress`
- **Cleanup:** `make phase-destroy PHASE=01-api-gateway-ingress`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

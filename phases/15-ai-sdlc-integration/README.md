# Phase 15: AI SDLC Application Integration

> **Scope:** Deferred (Post Phases 01–13)  
> **Guiding principle:** Connect application CI/CD, prompt/model promotion, and automated evaluation gates.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/15-ai-sdlc-integration`
- **LocalStack Services:** `codebuild,s3,iam,logs`
- **Run unit tests:** `make test-unit PHASE=15-ai-sdlc-integration`
- **Validate phase:** `make phase-validate PHASE=15-ai-sdlc-integration`
- **Cleanup:** `make phase-destroy PHASE=15-ai-sdlc-integration`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

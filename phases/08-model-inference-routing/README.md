# Phase 08: Model Inference & Routing

Multi-model routing, fallbacks, rate-limit handling, and prompt templates.

## Scope & Environment

- **Branch:** `phase/08-model-inference-routing`
- **LocalStack Services:** `bedrock,ssm,logs`
- **Run unit tests:** `make test-unit PHASE=08-model-inference-routing`
- **Validate phase:** `make phase-validate PHASE=08-model-inference-routing`
- **Cleanup:** `make phase-destroy PHASE=08-model-inference-routing`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

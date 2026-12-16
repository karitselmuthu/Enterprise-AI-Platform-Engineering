# Phase 09: Agent Runtime & Tools

Tool calling, sandboxing, execution budgets, and loop guardrails.

## Scope & Environment

- **Branch:** `phase/09-agent-runtime-tools`
- **LocalStack Services:** `lambda,stepfunctions,dynamodb,logs`
- **Run unit tests:** `make test-unit PHASE=09-agent-runtime-tools`
- **Validate phase:** `make phase-validate PHASE=09-agent-runtime-tools`
- **Cleanup:** `make phase-destroy PHASE=09-agent-runtime-tools`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

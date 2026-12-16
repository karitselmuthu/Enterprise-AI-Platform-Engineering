# Phase 06: Memory & Caching

Low-latency response caching, semantic cache, and short-term agent memory.

## Scope & Environment

- **Branch:** `phase/06-memory-caching`
- **LocalStack Services:** `dynamodb,ssm,logs`
- **Run unit tests:** `make test-unit PHASE=06-memory-caching`
- **Validate phase:** `make phase-validate PHASE=06-memory-caching`
- **Cleanup:** `make phase-destroy PHASE=06-memory-caching`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

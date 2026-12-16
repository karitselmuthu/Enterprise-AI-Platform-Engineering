# Phase 05: Messaging & Events

Asynchronous event buses, queues, DLQs, and backpressure handling.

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

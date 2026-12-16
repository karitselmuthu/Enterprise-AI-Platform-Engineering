# Phase 11: Observability, AgentOps, Evaluation and LLMOps

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Measure execution, evaluate quality, manage prompt versions and detect regressions.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/11-observability-agentops`
- **LocalStack Services:** `logs,cloudwatch,xray`
- **Run unit tests:** `make test-unit PHASE=11-observability-agentops`
- **Validate phase:** `make phase-validate PHASE=11-observability-agentops`
- **Cleanup:** `make phase-destroy PHASE=11-observability-agentops`

## Directory Layout

- `docs/`: Mandatory architecture, edge-case, failover, recovery, cost, and lessons-learned docs
- `src/`: Layer implementation (`application/`, `handlers/`, `config/`)
- `infrastructure/`: Terraform (`terraform/`) and scoped LocalStack config (`localstack/`)
- `tests/`: Unit, integration, negative, edge-case, failure-injection, failover, recovery, performance, and security suites
- `fixtures/`: Valid, invalid, and synthetic test payloads
- `scripts/`: `setup.sh`, `deploy.sh`, `validate.sh`, `destroy.sh`
- `reports/`: `test-results.md`, `failure-analysis.md`, `phase-assessment.md`

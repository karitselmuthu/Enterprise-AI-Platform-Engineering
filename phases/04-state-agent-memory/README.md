# Phase 04: State and Agent Memory Management

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Maintain durable state, contextual memory, privacy, retention and consistency.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## State & Memory Architecture

![State and Memory Lifecycle](docs/diagrams/state-memory-lifecycle.svg)

Source: [state-memory-lifecycle.html](docs/diagrams/state-memory-lifecycle.html) · [Architecture & Storage ADR-001](docs/architecture.md)

## Quick Links

- **Local Testing & Swagger Inputs:** [LOCAL_TESTING.md](LOCAL_TESTING.md) (Port `8004`, Swagger UI `/docs`)
- **Boundary Integration (`B-03` `03 + 04`):** [test_03_orchestration_04_state.py](../../tests/boundary/test_03_orchestration_04_state.py)
- **Phase Reports:** [phase-assessment.md](reports/phase-assessment.md) · [test-results.md](reports/test-results.md)

## Scope & Validation Commands

- **Branch:** `phase/04-state-agent-memory`
- **LocalStack Services:** `dynamodb,logs,iam` (RDS evaluated in [ADR-001](docs/adr/ADR-001-state-storage.md))
- **Smoke test:** `./phases/04-state-agent-memory/scripts/smoke-test.sh`
- **Validate phase:** `make phase-validate PHASE=04-state-agent-memory`
- **Boundary suite (`B-03`):** `make test-boundary`
- **DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 04-state-agent-memory`
- **Cleanup:** `make phase-destroy PHASE=04-state-agent-memory`

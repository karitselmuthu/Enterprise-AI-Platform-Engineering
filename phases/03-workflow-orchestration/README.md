# Phase 03: Workflow Orchestration

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enable controlled execution, retries, checkpoints, pause and resume.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## State Machine Overview

![Workflow State Machine](docs/diagrams/workflow-state-machine.svg)

Source: [workflow-state-machine.html](docs/diagrams/workflow-state-machine.html) · [Architecture Docs](docs/architecture.md)

## Quick Links

- **Local Testing & Swagger Inputs:** [LOCAL_TESTING.md](LOCAL_TESTING.md) (Port `8003`, Swagger UI `/docs`)
- **State Machine Contract:** [workflows/service-request.asl.json](workflows/service-request.asl.json) · [workflow-state-contract.md](docs/workflow-state-contract.md)
- **Phase Assessment:** [reports/phase-assessment.md](reports/phase-assessment.md) · [reports/test-results.md](reports/test-results.md)

## Scope & Validation Commands

- **Branch:** `phase/03-workflow-orchestration`
- **LocalStack Services:** `stepfunctions,lambda,logs,iam`
- **Smoke test:** `./phases/03-workflow-orchestration/scripts/smoke-test.sh`
- **Validate phase:** `make phase-validate PHASE=03-workflow-orchestration`
- **DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 03-workflow-orchestration`
- **Cleanup:** `make phase-destroy PHASE=03-workflow-orchestration`

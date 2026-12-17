# Phase 05: Messaging and Event Processing

> **Scope:** Active Scope (Phases 01–13)  
> **Guiding principle:** Enable asynchronous communication while preventing duplicate business outcomes.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Event Processing & DLQ Architecture

![Event Processing and DLQ Architecture](docs/diagrams/event-dlq-flow.svg)

Source: [event-dlq-flow.html](docs/diagrams/event-dlq-flow.html) · [Messaging ADR-001](docs/adr/ADR-001-messaging-pattern.md)

## Quick Links

- **Local Testing & Swagger Inputs:** [LOCAL_TESTING.md](LOCAL_TESTING.md) (Port `8005`, Swagger UI `/docs`)
- **Boundary Integration (`B-04` `03 + 05`, `B-05` `04 + 05`):** [test_03_orchestration_05_messaging.py](../../tests/boundary/test_03_orchestration_05_messaging.py) · [test_04_state_05_messaging.py](../../tests/boundary/test_04_state_05_messaging.py)
- **Phase Reports:** [phase-assessment.md](reports/phase-assessment.md) · [test-results.md](reports/test-results.md)

## Scope & Validation Commands

- **Branch:** `phase/05-messaging-events`
- **LocalStack Services:** `sqs,logs,iam` (SNS/EventBridge evaluated in [ADR-001](docs/adr/ADR-001-messaging-pattern.md))
- **Smoke test:** `./phases/05-messaging-events/scripts/smoke-test.sh`
- **Validate phase:** `make phase-validate PHASE=05-messaging-events`
- **Boundary suite (`B-04` & `B-05`):** `make test-boundary`
- **DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 05-messaging-events`
- **Cleanup:** `make phase-destroy PHASE=05-messaging-events`

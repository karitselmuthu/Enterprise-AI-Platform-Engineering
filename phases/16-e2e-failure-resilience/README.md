# Phase 16: End-to-End Failure and Resilience Validation

> **Scope:** Validated (Local + AWS Sandbox `ap-south-1`; multi-region DNS/FIS DR & live AI_SDLC_Setup/Ollama deferred)  
> **Guiding principle:** Execute controlled end-to-end resilience drills across API Gateway, Lambda, Step Functions, DynamoDB, S3, and CloudWatch Logs without affecting shared/production resources.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/16-e2e-failure-resilience`
- **LocalStack Services:** `apigateway,lambda,stepfunctions,dynamodb,s3,logs`
- **Local Port:** `8016` (see [LOCAL_TESTING.md](LOCAL_TESTING.md))
- **AWS Sandbox (`ap-south-1`):** Verified live in `infrastructure/aws-sandbox/` (`28 added` -> scenarios -> `28 destroyed`; see [docs/aws-sandbox-setup.md](docs/aws-sandbox-setup.md))
- **Run full validation:** `make phase-validate PHASE=16-e2e-failure-resilience`
- **Run DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 16-e2e-failure-resilience`
- **Cleanup:** `make phase-destroy PHASE=16-e2e-failure-resilience`

## Architecture & Directory Layout

- [docs/](docs/): Mandatory failure analysis, [architecture.md](docs/architecture.md) (with [resilience-architecture.svg](docs/diagrams/resilience-architecture.svg)), runbook, cost, lessons-learned, and [aws-sandbox-setup.md](docs/aws-sandbox-setup.md)
- [workflows/resilience-workflow.asl.json](workflows/resilience-workflow.asl.json): Step Functions ASL state machine (`Retry` + `Catch` + compensation)
- [src/](src/): FastAPI `:8016` resilience service (`application/`), AWS adapters & Lambda handler (`handlers/`), gated settings (`config/`)
- [infrastructure/](infrastructure/): LocalStack Terraform (`terraform/`) and isolated `ap-south-1` Terraform (`aws-sandbox/`)
- [tests/](tests/): All 9 test categories (`unit`, `integration`, `negative`, `edge_cases`, `failure_injection`, `failover`, `recovery`, `performance`, `security`)
- [fixtures/](fixtures/): Valid (`baseline-candidate.json`), invalid (`denied-access.json`), and synthetic fault scenarios (`fault-scenarios.json`)
- [reports/](reports/): [test-results.md](reports/test-results.md), [failure-analysis.md](reports/failure-analysis.md), [phase-assessment.md](reports/phase-assessment.md)

# Phase 16: End-to-End Failure and Resilience Validation

> **Scope:** Validated locally (`16/16` pytest + AI cascade) and in multi-region AWS Sandbox (`ap-south-1` + `ap-southeast-1`, Route 53 PHZ, AWS FIS control lifecycle, & live Claude/Ollama -> Step Functions cascade); Route 53 >61s DNS propagation changeover, FIS >4s data-plane packet drop, and raw Ollama triage readiness (`llama3.2-sdlc:8k`) remain open (`PRR-01`).  
> **Guiding principle:** Execute controlled end-to-end resilience drills across API Gateway, Lambda, Step Functions, DynamoDB, S3, CloudWatch Logs, Route 53, and AWS FIS without affecting shared/production resources.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/16-e2e-failure-resilience`
- **LocalStack Services:** `apigateway,lambda,stepfunctions,dynamodb,s3,logs`
- **Local Port:** `8016` (see [LOCAL_TESTING.md](LOCAL_TESTING.md))
- **AWS Sandbox (`ap-south-1` + `ap-southeast-1`):** Verified live in `infrastructure/aws-sandbox/` (`93 added` -> multi-region SFN/Route53 PHZ/FIS/AI cascade drills -> `93 destroyed`, `0` active resources; see [docs/aws-sandbox-setup.md](docs/aws-sandbox-setup.md))
- **Run full validation:** `make phase-validate PHASE=16-e2e-failure-resilience`
- **Run DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 16-e2e-failure-resilience`
- **Cleanup:** `make phase-destroy PHASE=16-e2e-failure-resilience`

## Architecture & Directory Layout

- [docs/](docs/): Failure analysis, [architecture.md](docs/architecture.md) (with [resilience-architecture.svg](docs/diagrams/resilience-architecture.svg)), failover strategy, runbook, cost, lessons-learned, and [aws-sandbox-setup.md](docs/aws-sandbox-setup.md)
- [workflows/resilience-workflow.asl.json](workflows/resilience-workflow.asl.json): Step Functions ASL state machine (`Retry` + `Catch` + compensation)
- [src/](src/): FastAPI `:8016` resilience service + AI cascade (`application/`), AWS Lambda worker + VPC DNS probe (`handlers/`), gated settings (`config/`)
- [infrastructure/](infrastructure/): LocalStack Terraform (`terraform/`) and multi-region + Route 53 + FIS Terraform (`aws-sandbox/`)
- [tests/](tests/): All 9 test categories (`unit`, `integration`, `negative`, `edge_cases`, `failure_injection`, `failover`, `recovery`, `performance`, `security`)
- [fixtures/](fixtures/): Valid (`baseline-candidate.json`), invalid (`denied-access.json`), and synthetic fault & SDLC cascade cases (`fault-scenarios.json`, `sdlc-cascade-cases.json`)
- [reports/](reports/): [test-results.md](reports/test-results.md), [failure-analysis.md](reports/failure-analysis.md), [phase-assessment.md](reports/phase-assessment.md)

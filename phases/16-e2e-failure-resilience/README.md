# Phase 16: End-to-End Failure and Resilience Validation

> **Scope:** Validated locally (`17/17` pytest + AI cascade) and in multi-region AWS Sandbox (`ap-south-1` + `ap-southeast-1`, 5-state Route 53 PHZ failover `83.72s`/`0.32s`, AWS FIS data-plane drops & alarm halts, and `PRR-03` Budget Action). Production triage uses Bedrock Claude (`global.anthropic.claude-sonnet-4-6`, synthetic data only) with code-enforced ordering (`enforce_triage_rules`), while Ollama is optional for local development only; live Bedrock remains blocked on the AWS account's Anthropic use-case form (`PRR-01`).  
> **Guiding principle:** Execute controlled end-to-end resilience drills across API Gateway, Lambda, Step Functions, DynamoDB, S3, CloudWatch Logs, Route 53, and AWS FIS without affecting shared/production resources.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/16-e2e-failure-resilience`
- **LocalStack Services:** `apigateway,lambda,stepfunctions,dynamodb,s3,logs`
- **Local Port:** `8016` (see [LOCAL_TESTING.md](LOCAL_TESTING.md))
- **AWS Sandbox (`ap-south-1` + `ap-southeast-1`):** Verified live in `infrastructure/aws-sandbox/` (`93` destroyed in initial Run 1 -> `106 added` / `106 destroyed` in Runs 2/3 with `budget_adapter_sandbox.tf`, `0` active resources, KMS 7d `PendingDeletion` only; see [docs/aws-sandbox-setup.md](docs/aws-sandbox-setup.md))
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

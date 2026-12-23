# Phase 17: Enterprise Architecture and Production-Readiness Review

> **Scope:** Validated (`CONDITIONAL_APPROVAL` for Local / AWS Sandbox; **`BLOCKED`** for Multi-Region Production until `PRR-01` closes)  
> **Guiding principle:** Conduct final architecture, security, FinOps, and operational readiness sign-off with transparent risk tracking.  
> **Workflow:** Understand → Design → Build → Test → Break → Recover → Validate → Document

## Scope & Environment

- **Branch:** `phase/17-production-readiness-review`
- **LocalStack Services:** `cloudwatch,iam,budgets,logs`
- **Local Port:** `8017` (see [LOCAL_TESTING.md](LOCAL_TESTING.md))
- **AWS Sandbox (`ap-south-1`):** Verified live in `infrastructure/aws-sandbox/` (`9 added` -> verified -> `9 destroyed`; see [docs/aws-sandbox-setup.md](docs/aws-sandbox-setup.md))
- **Run full validation:** `make phase-validate PHASE=17-production-readiness-review`
- **Run DevSecOps scan:** `./scripts/devsecops-scan.sh --phase 17-production-readiness-review`
- **Cleanup:** `make phase-destroy PHASE=17-production-readiness-review`

## Architecture & Directory Layout

- [docs/](docs/): [architecture.md](docs/architecture.md) (with [prr-architecture.svg](docs/diagrams/prr-architecture.svg)), problem statement, design decisions, edge cases, failover, recovery runbook, cost analysis, lessons learned, and [aws-sandbox-setup.md](docs/aws-sandbox-setup.md)
- [src/](src/): FastAPI `:8017` PRR engine (`application/`), read-only Phase `01–16` evidence collector & CloudWatch/IAM/Budgets adapter (`handlers/`), gated settings (`config/`)
- [infrastructure/](infrastructure/): LocalStack Terraform (`terraform/`) and isolated `ap-south-1` Terraform (`aws-sandbox/`)
- [tests/](tests/): All 9 test categories (`unit`, `integration`, `negative`, `edge_cases`, `failure_injection`, `failover`, `recovery`, `performance`, `security`)
- [fixtures/](fixtures/): Valid (`prr-sandbox.json`), invalid (`prr-blocked-prod.json`), and synthetic evaluation cases (`prr-eval-cases.json`)
- [reports/](reports/): [test-results.md](reports/test-results.md), [failure-analysis.md](reports/failure-analysis.md), [phase-assessment.md](reports/phase-assessment.md)

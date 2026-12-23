# Architecture — Enterprise Architecture and Production-Readiness Review

> **Question answered:** How does this layer work?

![Phase 17 Production-Readiness Review Architecture](diagrams/prr-architecture.svg)

*Source:* [prr-architecture.html](diagrams/prr-architecture.html)

## Core Components

1. **Evidence Collector (`src/handlers/evidence_collector.py`):** Scans built Phases `01–16` read-only for assessments, `LOCAL_TESTING.md`, hardened `Dockerfile`s, and `recovery-runbook.md` files without mutating upstream layers.
2. **PRR Gate Engine & Risk Register (`src/application/prr_engine.py`):** Evaluates five pillars (`Architecture & Contracts`, `Security & DevSecOps`, `Reliability & Resilience`, `FinOps & Quotas`, `Observability & Runbooks`), tracks open risks (`PRR-01..03`), and computes `APPROVED`, `CONDITIONAL_APPROVAL`, or `BLOCKED`.
3. **Sign-Off & Waiver Guard (`src/application/router.py`):** Blocks release sign-off (`409 SIGNOFF_BLOCKED`) whenever blocking gaps remain and requires `allow_critical_override=true` to waive production-blocking risks.
4. **Governance Adapter (`cloudwatch, iam, budgets, logs`):** Emits KMS-encrypted, scrubbed audit logs and `ReadinessBlockedCount` metrics wired to CloudWatch Alarms, Dashboards, and the `USD 15` AWS Budget cap.

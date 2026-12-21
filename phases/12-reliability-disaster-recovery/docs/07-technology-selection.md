# Step 06 — Technology Selection (`12-reliability-disaster-recovery`)

![Reliability Architecture & LocalStack Mapping](diagrams/reliability-architecture-selection.svg)

*Source: [reliability-architecture-selection.html](diagrams/reliability-architecture-selection.html)*

- **LocalStack (`s3,dynamodb,route53,logs`):** All four AWS services in Phase 12's README are supported in LocalStack Community 3.8, while automated unit/boundary suites execute in-memory using `HealthService` + `RecoveryController` so `tests/` run offline on an 8 GB Mac in < 0.5s.
- **ADR:** [ADR-001-active-passive-failover.md](adr/ADR-001-active-passive-failover.md)

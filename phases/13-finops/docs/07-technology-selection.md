# Step 06 — Technology Selection (`13-finops`)

![FinOps Architecture & AWS Billing Mapping](diagrams/finops-architecture-selection.svg)

*Source: [finops-architecture-selection.html](diagrams/finops-architecture-selection.html)*

- **LocalStack Service Reality (`ce,budgets,cloudwatch,logs`):** LocalStack Community 3.8 supports `cloudwatch` and `logs`, while full AWS Cost Explorer (`ce`) and AWS Budgets (`budgets`) billing calculation APIs require Pro/live AWS billing accounts. Accordingly, Phase 13 validates cost calculation and budget alerting locally with synthetic rate tables (`finops-targets.yaml`) and defines CloudWatch + AWS Budgets alerts cleanly in Terraform.
- **ADR:** [ADR-001-finops-attribution.md](adr/ADR-001-finops-attribution.md)

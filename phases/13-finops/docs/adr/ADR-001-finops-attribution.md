# ADR-001: Synthetic Rate Attribution & Proactive Budget Evaluator

- **Status:** Accepted
- **Phase:** `13-finops`

## Decision

Implement deterministic token + compute unit-economics calculation (`CostService`) and multi-tier budget alerts (`BudgetEvaluator`) driven by `config/finops-targets.yaml`, requiring mandatory allocation tags on every ingested record.

## Consequences

- Reproducible FinOps assertions locally without AWS billing spend, clear `80%` early-warning alerts, and automated model downgrade guidance.

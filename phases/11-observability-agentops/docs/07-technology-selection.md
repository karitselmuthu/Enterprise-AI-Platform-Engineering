# Step 06 — Technology Selection (`11-observability-agentops`)

![Observability Architecture & LocalStack Mapping](diagrams/observability-architecture-selection.svg)

*Source: [observability-architecture-selection.html](diagrams/observability-architecture-selection.html)*

- **LocalStack Support (`logs,cloudwatch,xray`):** CloudWatch Logs (`logs`) and CloudWatch Metrics/Alarms (`cloudwatch`) are supported in LocalStack Community 3.8, while X-Ray trace ingestion/analytics work reliably offline with an in-memory OpenTelemetry-compatible span store (`TelemetryService`) plus LocalStack/AWS CloudWatch & X-Ray Terraform declarations.
- **Decisions:** [ADR-001-telemetry-and-eval.md](adr/ADR-001-telemetry-and-eval.md)

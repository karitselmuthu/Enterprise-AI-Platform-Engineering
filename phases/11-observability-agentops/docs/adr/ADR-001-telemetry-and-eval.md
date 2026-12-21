# ADR-001: Bounded In-Memory Telemetry Buffer & Deterministic Evaluation Harness

- **Status:** Accepted
- **Phase:** `11-observability-agentops`

## Decision

Implement an OpenTelemetry-style correlated span recorder with bounded exporter outage buffering (`1000` events max) and a deterministic evaluation scorer checking groundedness, prompt version validity, safety status, and latency SLAs locally, mapped to CloudWatch Logs/Alarms + X-Ray Sampling Rules in Terraform.

## Consequences

- Zero heavy external collector or judge-LLM runtime needed on an 8 GB Mac; sub-5 ms telemetry ingestion; clear regression detection and safe zero-secret redaction across `logs` and `traces`.

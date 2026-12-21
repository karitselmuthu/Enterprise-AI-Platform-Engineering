# Step 03 — Functional Requirements (`11-observability-agentops`)

| ID | Requirement | Validation |
|---|---|---|
| `FR-11-001` | Ingest correlated trace spans (`trace_id`, `correlation_id`, `layer`, `prompt_version`, `latency_ms`, `status`) | Unit & integration tests |
| `FR-11-002` | Redact sensitive PII/tokens before persisting or exporting trace metadata | Security & unit tests |
| `FR-11-003` | Aggregate latency & outcome metrics (`/metrics`) including buffer depth and regression counts | Integration & performance tests |
| `FR-11-004` | Validate and register pinned prompt versions (`prompt_registry`) | Negative & unit tests |
| `FR-11-005` | Score outputs against `min_eval_score` and flag regressions (`regression_detected`) | Evaluation tests |
| `FR-11-006` | Buffer events up to `buffer_max_events` on exporter outage and flush on recovery | Failure-injection & recovery tests |

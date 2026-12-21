# Step 05 — Architecture (`11-observability-agentops`)

![Observability, Evaluation & LLMOps Flow](diagrams/observability-flow.svg)

*Source: [observability-flow.html](diagrams/observability-flow.html)*

## Pipeline Stages

1. **Trace & Log Ingestion (`POST /telemetry/traces`):** Receives correlated execution spans (`correlation_id`, `layer`, `prompt_version`, `latency_ms`, `attributes`).
2. **Telemetry Redactor (`redactor.sanitize_attributes`):** Scrubs API keys, synthetic tokens, SSNs, and email addresses before buffering or persistence.
3. **Exporter Buffer & Recovery:** Writes to the active exporter; during simulated exporter outages, buffers spans in-memory (`buffer_max_events: 1000`) and flushes cleanly when restored.
4. **Prompt Version Registry & Evaluation (`POST /evaluations/run`):** Validates `prompt_version`, scores groundedness/completeness/policy compliance/latency, and flags quality regressions (`regression_detected`).
5. **Metrics & Trace Query (`GET /metrics`, `GET /telemetry/traces`):** Exposes operational counters, latencies, buffer depth, and correlation queries.

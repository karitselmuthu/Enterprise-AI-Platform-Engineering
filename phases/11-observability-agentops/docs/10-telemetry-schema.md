# Step 08 — Telemetry & Evaluation Schema (`11-observability-agentops`)

See [trace-event.json](../contracts/trace-event.json) and [evaluation-result.json](../contracts/evaluation-result.json). All spans carry `correlation_id`, `trace_id`, `layer`, `operation`, `status`, `latency_ms`, `prompt_version`, and redacted `attributes`.

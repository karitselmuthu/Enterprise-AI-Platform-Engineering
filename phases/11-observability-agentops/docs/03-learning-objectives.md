# Step 02 — Learning Objectives (`11-observability-agentops`)

- Correlate multi-step execution logs, spans, and metrics by `correlation_id` and `trace_id`.
- Version prompts explicitly (`prompt_version`) so model or instruction regressions can be isolated cleanly.
- Score AI outputs deterministically on relevance/completeness, policy compliance, and latency SLAs (`eval_score`).
- Enforce zero-secret telemetry redaction before storage or export to CloudWatch / X-Ray.
- Buffer telemetry safely during exporter outages without crashing business execution, then flush cleanly on recovery.

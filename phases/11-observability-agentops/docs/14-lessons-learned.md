# Step 15 — Lessons Learned (`11-observability-agentops`)

1. Redacting both sensitive attribute keys (`authorization`, `token`, `secret`) and regex token patterns inside nested dicts prevents accidental credential leakage into X-Ray or CloudWatch Logs.
2. Bounded buffering during exporter failures decouples telemetry transport health from business request completion.
3. Explicitly rejecting unregistered prompt versions (`400 UNKNOWN_PROMPT_VERSION`) stops unreviewed prompt changes from bypassing LLMOps regression tracking.

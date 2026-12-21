# Step 14 — Recovery Runbook (`11-observability-agentops`)

1. During exporter outage (`/ready -> buffering`), verify `buffered_count` stays within `buffer_max_events`.
2. Restore exporter (`POST /telemetry/exporter/toggle` with `{"exporter_outage": false}`).
3. Verify `flushed_count` transfers buffered spans into `exported_count` and `/ready` returns `ready`.

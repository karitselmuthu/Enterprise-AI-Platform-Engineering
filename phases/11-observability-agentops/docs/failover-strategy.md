# Failover Strategy — Phase 11 (`11-observability-agentops`)

- **Fail-Open Telemetry Buffer:** When downstream log/trace exporters fail, spans buffer in-memory (`fail_open` telemetry posture) so user-facing evaluation and security calls keep executing cleanly.
- **Automatic Recovery Flush:** Clearing `exporter_outage` immediately drains buffered spans into exported storage in FIFO order.

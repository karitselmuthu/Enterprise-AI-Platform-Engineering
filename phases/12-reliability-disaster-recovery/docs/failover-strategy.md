# Failover Strategy — Phase 12 (`12-reliability-disaster-recovery`)

- **Active-Passive Regional Routing (`us-east-1` -> `us-west-2`):** Shifts active traffic route automatically when `primary_failure_streak >= failover_threshold` and `secondary_healthy=true`.
- **Controlled Failback:** Occurs only through `POST /dr/recover` after SHA-256 snapshot integrity passes.

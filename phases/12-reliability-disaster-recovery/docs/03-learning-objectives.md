# Step 02 — Learning Objectives (`12-reliability-disaster-recovery`)

- Distinguish **RTO** (time to restore service) from **RPO** (maximum acceptable data loss window).
- Prevent flapping via consecutive failure thresholds (`failover_threshold`) before shifting DNS/traffic routes.
- Validate backup integrity via SHA-256 checksums before restoring state so corrupt snapshots fail fast.
- Rehearse game-day fault injection, failover, and controlled primary recovery/failback.

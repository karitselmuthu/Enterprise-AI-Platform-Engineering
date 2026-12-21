# Step 05 — Architecture & DR Recovery Flow (`12-reliability-disaster-recovery`)

![Reliability, Failover & DR Flow](diagrams/recovery-flow.svg)

*Source: [recovery-flow.html](diagrams/recovery-flow.html)*

1. **Continuous Health Probes (`HealthService`):** Tracks primary (`us-east-1`) and secondary (`us-west-2`) liveness and failure counts.
2. **Checkpoint Replication (`RecoveryController.create_snapshot`):** Writes versioned payload + SHA-256 checksum to primary & replicated standby store (`S3`/`DynamoDB` equivalent).
3. **Threshold-Gated Failover:** When primary reaches `failover_threshold` consecutive failures and secondary is healthy, active route switches deterministically to `secondary` (`Route53` failover record).
4. **Verified Recovery & Failback:** On restoration, `RecoveryController.recover_primary` validates the standby snapshot checksum, restores primary state, checks `RTO <= rto_seconds` & `RPO <= rpo_seconds`, and fails back cleanly.

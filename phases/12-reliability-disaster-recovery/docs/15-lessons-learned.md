# Step 15 — Lessons Learned (`12-reliability-disaster-recovery`)

1. **Anti-Flapping Thresholds Matter:** Requiring `failover_threshold=2` consecutive failed probes stops transient blips from churning cross-region DNS/state.
2. **Backup Verification Before Mutation:** Computing canonical SHA-256 digests prior to state restoration guarantees corrupt backups never overwrite healthy active state.
3. **Clear Dual-Region Failure Mode:** Reporting explicit `503 ALL_REGIONS_UNAVAILABLE` prevents blind retry storms when no healthy standby remains.

# Step 11 — Test Scenarios (`12-reliability-disaster-recovery`)

- `fixtures/failures/failure-profiles.json`: Single-probe anti-flapping case vs threshold failover case (`failover_threshold=2`).
- `fixtures/recovery/checkpoints.json`: Versioned state snapshots replicated across regions.
- `fixtures/invalid/missing-snapshot.json`: Missing backup restore (`404 SNAPSHOT_NOT_FOUND`).

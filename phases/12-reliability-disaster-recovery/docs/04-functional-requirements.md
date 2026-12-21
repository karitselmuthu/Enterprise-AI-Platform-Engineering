# Step 03 — Functional Requirements (`12-reliability-disaster-recovery`)

| ID | Requirement | Validation |
|---|---|---|
| `FR-12-001` | Track health probes & failure streaks across `primary` (`us-east-1`) and `secondary` (`us-west-2`) | Unit & integration tests |
| `FR-12-002` | Automatically fail over to `secondary` once `primary` consecutive failures hit `failover_threshold` | Failover tests |
| `FR-12-003` | Create & replicate versioned checkpoints with SHA-256 checksum verification | Unit & recovery tests |
| `FR-12-004` | Reject corrupt or checksum-mismatched snapshots before recovery mutates live state | Failure-injection & negative tests |
| `FR-12-005` | Restore primary health, resync latest verified snapshot, and execute safe failback measuring RTO/RPO | Recovery tests |

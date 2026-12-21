# Edge Cases — Phase 12 (`12-reliability-disaster-recovery`)

- Single unhealthy probe followed by healthy probe resets `primary_failure_streak` to `0` without switching `active_region`.
- Corrupted standby backup leaves live `active_state` completely untouched (`422 CHECKSUM_MISMATCH`).
- Unknown `snapshot_id` fails with explicit `404 SNAPSHOT_NOT_FOUND`.

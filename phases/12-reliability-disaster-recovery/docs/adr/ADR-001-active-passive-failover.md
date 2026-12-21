# ADR-001: Active-Passive Threshold Failover & SHA-256 Verified Recovery

- **Status:** Accepted
- **Phase:** `12-reliability-disaster-recovery`

## Decision

Use active-passive regional routing (`us-east-1` -> `us-west-2`) gated by `failover_threshold = 2` consecutive health probe failures, paired with SHA-256 checksummed state checkpoints and explicit RTO/RPO measurement on primary restoration.

## Consequences

- Prevents single-probe jitter failovers, blocks corrupt backup restores (`CHECKSUM_MISMATCH`), and measures real recovery timings against `rto_seconds = 5.0`.

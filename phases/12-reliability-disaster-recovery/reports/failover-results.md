# Failover Results — Phase 12 (`12-reliability-disaster-recovery`)

- `test_threshold_failover_shifts_traffic_to_secondary`: `2` consecutive failed primary probes shifted `active_region` -> `us-west-2` (`failover_active=True`).
- `test_single_failure_then_healthy_probe_resets_streak_without_failover`: `1` failure followed by healthy probe kept `active_region == "us-east-1"` (`failover_active=False`).

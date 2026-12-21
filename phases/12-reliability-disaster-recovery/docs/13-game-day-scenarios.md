# Step 13 — Game-Day Scenarios (`12-reliability-disaster-recovery`)

1. **Primary Endpoint Outage:** Simulate 2 failed probes -> Route53-style traffic shifts to `us-west-2`.
2. **Standby Snapshot Bit-Rot:** Tamper snapshot payload -> `recover_primary` aborts with HTTP `422 CHECKSUM_MISMATCH`.
3. **Dual-Region Blackout:** Both `primary` and `secondary` unhealthy -> `/dr/probe` surfaces HTTP `503 ALL_REGIONS_UNAVAILABLE`.

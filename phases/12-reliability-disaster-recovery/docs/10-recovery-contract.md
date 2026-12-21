# Step 08 — Recovery & Failover Contract (`12-reliability-disaster-recovery`)

- `POST /dr/snapshots`: Creates versioned checkpoint returning `snapshot_id` & `checksum_sha256`.
- `POST /dr/probe`: Records health probe; once `primary` hits `failover_threshold`, shifts `active_region` -> `secondary`. Both unhealthy returns HTTP `503 ALL_REGIONS_UNAVAILABLE`.
- `POST /dr/recover`: Restores `primary` from verified snapshot checksum (`422 CHECKSUM_MISMATCH` on tamper), computes `rto_ms` & `rto_met`, and shifts `active_region` -> `primary`.

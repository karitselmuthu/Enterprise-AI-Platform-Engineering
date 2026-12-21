# Failure Analysis — Phase 12 (`12-reliability-disaster-recovery`)

- Tampered standby snapshot triggers `422 CHECKSUM_MISMATCH` cleanly without corrupting live `active_state`.
- Simultaneous primary + secondary failure triggers `503 ALL_REGIONS_UNAVAILABLE` and `/ready -> unavailable`.

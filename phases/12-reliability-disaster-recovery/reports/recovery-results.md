# Recovery Results — Phase 12 (`12-reliability-disaster-recovery`)

- `test_failover_then_primary_recovery_meets_rto_and_rpo`: Triggered threshold failover (`us-east-1` -> `us-west-2`), restored latest verified checkpoint `snap-0002`, confirmed `rto_met == True` (`<= 5.0s`), `rpo_met == True` (`<= 1.0s`), and failed back cleanly to `us-east-1`.

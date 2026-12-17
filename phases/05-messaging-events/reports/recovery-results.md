# Recovery Results — Phase 05 (Messaging and Event Processing)

| Recovery Scenario | Observed Behavior | Evidence |
| :--- | :--- | :--- |
| Dead-Letter Queue (DLQ) replay | Replayed quarantined item (`replayed_count=1`, `dlq_depth=0`), re-consumed cleanly with `business_outcomes_applied=1` | `test_dlq_replay_recovers_failed_message_without_duplication` |
| Primary worker failover | Switched to `standby-consumer` (`failover_used=true`) cleanly without message loss | `test_primary_worker_unhealthy_fails_over_to_standby_consumer` |
| Boundary `B-04` (`03 + 05`) | Workflow published `3` duplicate copies; exactly `1` business side effect executed (`duplicates_prevented=2`) | `test_workflow_publishes_worker_message_and_duplicates_produce_one_outcome` |
| Boundary `B-05` (`04 + 05`) | Consumer crashed between Phase 04 `PUT /state` (`v1`) and Phase 05 ACK; visibility expiry redelivered and deduplicated with Phase 04 remaining at `version=1` | `test_interrupt_between_state_update_and_ack_recovers_without_duplicate_effect` |

# Test Scenarios — Phase 05 (Messaging and Event Processing)

| ID | Category | Scenario | Expected Outcome |
| :--- | :--- | :--- | :--- |
| MSG-01 | Idempotent Publish/Consume | Deliver `duplicate_count=3` copies of same `idempotency_key` | `1` business side effect applied, `2` skipped (`DUPLICATE_SKIPPED`) |
| MSG-02 | Delayed Delivery | Enqueue with `delay_seconds=0.08` | Hidden on immediate poll (`0` received), visible after delay |
| MSG-03 | Poison Isolation | `simulate_poison=true` | Immediate quarantine to DLQ (`MOVED_TO_DLQ`) without halting queue |
| MSG-04 | Transient Retry Exhaustion | `simulate_transient_failures=3` (`max_receive_count=3`) | Retries twice, routes to DLQ on 3rd failure |
| MSG-05 | Crash Before ACK | `simulate_crash_before_ack=true` -> `/queue/expire-visibility` | Side effect executes once; redelivered copy skips duplicate (`DUPLICATE_SKIPPED`) |
| MSG-06 | DLQ Replay | `POST /dlq/replay` (`clear_faults=true`) | Moves quarantined item back to main queue; processed cleanly |
| MSG-07 | Boundaries B-04 & B-05 | `03+05` workflow duplicates & `04+05` crash-before-ACK around state write | Exactly 1 business outcome & version=1 state consistency |

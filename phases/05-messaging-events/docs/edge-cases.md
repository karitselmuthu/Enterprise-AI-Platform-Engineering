# Edge Cases — Phase 05 (Messaging and Event Processing)

| Case | Trigger | Observed Behavior |
| :--- | :--- | :--- |
| Duplicate deliveries | Multiple copies sharing `(tenant_id, idempotency_key)` | Only first executes business hook; subsequent copies return `DUPLICATE_SKIPPED` and ACK cleanly |
| Visibility expiry mid-flight | Consumer crashes after side effect, before ACK | Lease expires -> broker redelivers -> idempotency skips duplicate outcome |
| Delayed visibility | `delay_seconds > 0` | Unavailable on immediate consume until delay elapses |
| Queue capacity saturation | Exceeding `MSG_MAX_QUEUE_DEPTH` | Returns `503 QUEUE_CAPACITY_EXCEEDED` cleanly |
| Empty poll / empty DLQ | Calling `/consume` or `/dlq/replay` on empty queues | Returns `received=0` / `replayed_count=0` safely |

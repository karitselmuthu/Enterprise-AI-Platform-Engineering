# Failover Strategy — Phase 05 (Messaging and Event Processing)

1. **Worker Standby Failover:** When `MSG_FAILOVER_ENABLED=true` and `primary-consumer` is unhealthy, `EventConsumer` automatically dispatches execution to `standby-consumer` (`failover_used=true`).
2. **At-Least-Once Re-delivery & DLQ Quarantine:** Unacknowledged or transiently failed deliveries return to the ready queue when visibility expires, capped at `max_receive_count` before moving to the DLQ so healthy messages never starve behind poison items.
3. **Broker Outage Handling:** Unavailable broker immediately flips `/ready` to `503` and fails publish/consume cleanly with `503 BROKER_UNAVAILABLE`.

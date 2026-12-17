# Failure Analysis — Phase 05 (Messaging and Event Processing)

| Fault Scenario | Observed Outcome | Verification |
| :--- | :--- | :--- |
| Consumer crash after business side effect, before ACK | Left message inflight (`CRASHED_BEFORE_ACK`), visibility expiry triggered redelivery, `IdempotencyLedger` skipped duplicate (`DUPLICATE_SKIPPED`) | `test_consumer_crash_before_ack_and_visibility_expiry_dedup` |
| Transient failure retry exhaustion (`3` fails, max `3`) | Retried twice, moved cleanly to DLQ on 3rd failure (`dlq_depth` incremented) | `test_retry_exhaustion_poison_dlq_and_broker_outage` |
| Poison message injection (`simulate_poison=true`) | Quarantined immediately to DLQ without stalling healthy queue traffic | `test_retry_exhaustion_poison_dlq_and_broker_outage` |
| Broker outage | `/ready` returned `503`; publish returned `503 BROKER_UNAVAILABLE` | `test_retry_exhaustion_poison_dlq_and_broker_outage` |

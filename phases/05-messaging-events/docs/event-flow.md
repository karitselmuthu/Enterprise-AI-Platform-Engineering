# Event Flow — Phase 05 (Messaging and Event Processing)

1. **Publish:** `POST /messages/publish` validates `EventEnvelope` (`idempotency_key`, `tenant_id`, `event_type`, `payload`) and enqueues to the active SQS-style queue (optionally creating duplicate broker deliveries when `duplicate_count > 1`).
2. **Deliver & Visibility Lease:** `POST /messages/consume` leases ready messages up to `visibility_timeout_seconds` and increments `receive_count`.
3. **Idempotent Execution:** Consumer checks `(tenant_id, idempotency_key)` against `IdempotencyLedger` before applying business side effects. Repeated deliveries or retries after crash-before-ACK skip re-executing business side effects (`duplicate_skipped: true`) and acknowledge cleanly.
4. **Retry & DLQ Redrive:** Transient failures release the lease (or wait for visibility expiry). Once `receive_count >= max_receive_count`, or on unrecoverable poison/malformed messages exhausted through retries, messages move to the Dead-Letter Queue (`DLQ`).
5. **DLQ Replay:** `POST /dlq/replay` drains DLQ messages back to the main queue so remediated events run cleanly through the idempotent consumer.

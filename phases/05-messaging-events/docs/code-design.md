# Code Design — Phase 05 (Messaging and Event Processing)

## Module Responsibilities
- `handlers/queue_broker.py`: Owns queue storage (`_ready`, `_inflight`, `_dlq`), tracks `visibility_deadline` and `receive_count`, expires un-acked in-flight leases, moves messages exceeding `max_receive_count` to DLQ, and exposes `SQSAdapter` for `boto3`.
- `handlers/idempotency.py`: Tracks `(tenant_id, idempotency_key)` -> `BusinessOutcome`, executes business side-effect hooks at most once, and guarantees duplicate redeliveries return cached outcomes safely.
- `application/publisher.py`: Validates `PublishMessageRequest`, constructs `EventEnvelope`, and pushes 1 or more deliveries (`duplicate_count`) onto the broker.
- `application/consumer.py`: Pulls visible messages, routes transient failures to retry/visibility expiry and permanent/poison payloads to DLQ, supports standby processor failover, and safely replays DLQ messages.

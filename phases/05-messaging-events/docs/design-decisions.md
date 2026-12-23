# Design Decisions — Phase 05 (Messaging and Event Processing)

Phase 05 adopts **Amazon SQS Standard + Dead-Letter Queue (DLQ)** paired with **durable, cross-replica consumer idempotency** (`ADR-001`), adding SNS or EventBridge only if true multi-subscriber fan-out or complex cross-service event routing is introduced later.

## Delivery Semantics vs. Side-Effect Guarantees

- **SQS Standard transport guarantee (`at-least-once`):** Amazon SQS Standard delivers each message at least once and may deliver duplicate copies or redeliver an unacknowledged message if a worker crashes or exceeds `visibility_timeout_seconds`.
- **Consumer side-effect guarantee (`at-most-once / effectively-once` when using persistent idempotency):** Process-local memory cannot protect across consumer restarts or multiple replicas. Phase 05 backs `IdempotencyLedger` with a durable, conditional `IdempotencyStore` (`SQLiteIdempotencyStore` using `BEGIN IMMEDIATE` WAL locks for local/single-node testing, or `DynamoDBIdempotencyStore` using conditional `PutItem`/`UpdateItem` expressions for multi-replica deployments).
- **Lease & retention separation:** Conditional claims acquire an `IN_PROGRESS` execution lease (`lease_expires_at` + fencing `claim_token`). Active `IN_PROGRESS` records omit `retention_ttl_at` so storage retention cleanup never deletes an in-flight lease or allows a concurrent replica to duplicate an active operation. Only completed (`SUCCEEDED`) or failed/retryable (`FAILED`) records receive a retention TTL.

See [adr/ADR-001-messaging-pattern.md](adr/ADR-001-messaging-pattern.md) and [technology-selection.md](technology-selection.md).

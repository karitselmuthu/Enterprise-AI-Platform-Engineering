# Message Contracts — Phase 05 (Messaging and Event Processing)

## `EventEnvelope` Schema
- `message_id` (UUID string, unique per broker delivery/publish)
- `idempotency_key` (`1–64` chars, business-unique key checked by consumer ledger)
- `tenant_id` (`^[a-zA-Z0-9_-]+$`)
- `event_type` (`service.requested` | `workflow.task.dispatched` | `state.checkpoint.saved` | `notification.dispatch`)
- `payload` (JSON object; sensitive keys redacted before audit logs)
- `correlation_id` (optional trace correlation string)
- `created_at` (ISO UTC timestamp)

## Processing Guarantees
- **Delivery guarantee:** At-least-once from queue (`SQS` Standard semantics).
- **Business outcome guarantee:** At-most-once side effect per `(tenant_id, idempotency_key)` enforced by consumer `IdempotencyLedger`.
- **Duplicate detection:** Recorded in `ConsumeItemResult.duplicate_skipped = true`; message is still acknowledged so it leaves the queue cleanly.

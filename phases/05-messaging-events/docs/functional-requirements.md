# Functional Requirements — Phase 05 (Messaging and Event Processing)

| ID | Requirement | Acceptance Condition |
| :--- | :--- | :--- |
| FR-001 | Publish validated event messages | `POST /messages/publish` accepts `EventEnvelope` (and optional `duplicate_count`) and enqueues to main queue |
| FR-002 | Consume and acknowledge messages | `POST /messages/consume` processes ready messages and removes succeeded items from queue |
| FR-003 | Prevent duplicate business outcomes | Delivering the same `idempotency_key` multiple times (duplicate publish, retry, or replay) applies business side effect at most once |
| FR-004 | Enforce bounded retries & visibility | Transient consumer errors or missed ACKs increment `receive_count` and re-queue until `max_receive_count` |
| FR-005 | Quarantine poison & exhausted messages to DLQ | Malformed/permanent failures move to DLQ cleanly when redrive limit is reached |
| FR-006 | Safe DLQ replay | `POST /dlq/replay` moves quarantined messages back to the active queue without re-triggering already-completed keys |
| FR-007 | Worker dependency failover | Unavailable primary worker fails over cleanly to standby processor when `failover_enabled=true` |
| FR-008 | Health & readiness probes | `/health` reports `ok`; `/ready` returns `503` when broker unavailable |
| FR-009 | SQS `boto3` & Terraform parity | `SQSAdapter` maps send/receive/delete/redrive cleanly to SQS / LocalStack |

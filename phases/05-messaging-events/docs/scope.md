# Scope — Phase 05 (Messaging and Event Processing)

## In Scope
- Publishing validated `EventEnvelope` payloads with explicit `idempotency_key` and optional enqueue delay.
- Point-to-point SQS Standard queue semantics: `visibility_timeout_seconds`, `receive_count`, `acknowledge`, retry redelivery, and automatic DLQ redrive (`max_receive_count`).
- Consumer idempotency ledger preventing duplicate business outcomes under duplicate publishes, visibility expiration, consumer crashes before ACK, and DLQ replays.
- Standby consumer failover when primary worker dependency is unavailable.
- Terraform + LocalStack SQS + DLQ + CloudWatch Logs + scoped IAM templates, plus boundary tests **B-04 (`03 + 05`)** and **B-05 (`04 + 05`)**.

## Out of Scope
- Multi-topic SNS fan-out and EventBridge rule buses unless multiple independent subscriber groups are introduced (documented in ADR-001).
- Long-term distributed cache invalidation (Phase 06).

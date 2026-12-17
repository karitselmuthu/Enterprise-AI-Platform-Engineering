# Design Decisions — Phase 05 (Messaging and Event Processing)

Phase 05 adopts **Amazon SQS Standard + Dead-Letter Queue (DLQ)** paired with explicit **consumer idempotency** (`ADR-001`), adding SNS or EventBridge only if true multi-subscriber fan-out or complex cross-service event routing is introduced later.

See [adr/ADR-001-messaging-pattern.md](adr/ADR-001-messaging-pattern.md) and [technology-selection.md](technology-selection.md).

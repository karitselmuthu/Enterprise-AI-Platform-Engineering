# Core Concepts — Phase 05 (Messaging and Event Processing)

1. **Producer / Queue Decoupling:** Producers return `202 Accepted` once persisted in the queue without blocking on consumer speed.
2. **Visibility Timeout:** Receiving a message hides it temporarily from other consumers until either `acknowledge()` deletes it or visibility expires and the queue redelivers it.
3. **Consumer Idempotency:** Tracking processed `idempotency_key` values ensures at-least-once delivery yields at-most-once business side effects.
4. **Dead-Letter Queue (DLQ) & Redrive:** After `max_receive_count` failed attempts, problematic or poison messages move to a separate DLQ for inspection and controlled replay.

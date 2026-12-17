# Business Problem — Phase 05 (Messaging and Event Processing)

## Why We Need Asynchronous Messaging

Synchronous request/response calls tie caller availability directly to downstream processing speed. When a downstream consumer slows down, restarts, or suffers a transient failure, callers experience timeouts or dropped requests. Moving background work behind an asynchronous queue decouples producers from consumers and buffers spikes cleanly.

However, distributed queues (`SQS`, `SNS`, `EventBridge`) provide **at-least-once delivery**, not exactly-once business execution: visibility timeouts expire, consumers crash before acknowledging (`DeleteMessage`), and network retries re-send the same event.

## Core Guarantee

Delivering the same message more than once must **never** create more than one business side effect. Consumers enforce business-level **idempotency**, while unrecoverable poison messages route deterministically to a **Dead-Letter Queue (DLQ)** after bounded retries (`max_receive_count`).

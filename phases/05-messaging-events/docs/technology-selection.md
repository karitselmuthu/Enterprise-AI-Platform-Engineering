# Technology Selection — Phase 05 (Messaging and Event Processing)

| Option | Purpose | Included in Phase 05? | Rationale |
| :--- | :--- | :---: | :--- |
| **Amazon SQS Standard + Redrive DLQ** | Buffering work queue, visibility leases, bounded retries, DLQ quarantine | **Yes (Primary)** | Simple point-to-point decoupling, backpressure buffering, deterministic DLQ redrive |
| **Amazon SNS** | Pub/sub fan-out to N independent downstream queues/endpoints | Deferred | Only one worker queue consumes these service events right now (see ADR-001) |
| **Amazon EventBridge** | Cross-domain event bus with content-based routing & external SaaS partners | Deferred | Adds extra bus/rule configuration unnecessary for single-queue async worker dispatch |
| **Consumer `IdempotencyLedger`** | Prevents duplicate business side effects on at-least-once delivery | **Yes (Mandatory)** | Standard SQS delivers at-least-once; consumer idempotency guarantees at-most-once outcome |

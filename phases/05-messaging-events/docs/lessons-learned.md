# Lessons Learned — Phase 05 (Messaging and Event Processing)

1. **Delivery Semantics vs. Business Outcome Semantics:** Standard queues guarantee *at-least-once* delivery, never exactly-once business processing; `IdempotencyLedger` keyed by `(tenant_id, idempotency_key)` is what makes duplicate deliveries, crashes before ACK, and DLQ replays safe.
2. **Scoped Infrastructure (`ADR-001`):** Implementing SQS Standard + DLQ without pulling in unused SNS topics and EventBridge buses keeps Terraform, LocalStack RAM, and failure debugging crisp and proportional to actual requirements.
3. **Boundary Value (`B-04` & `B-05`):** Interrupting execution between a Phase 04 state write and Phase 05 queue ACK proved end-to-end that checkpoint recovery + consumer idempotency preserves exact consistency without double side effects.

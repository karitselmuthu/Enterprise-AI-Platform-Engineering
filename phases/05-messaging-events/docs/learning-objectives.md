# Learning Objectives — Phase 05 (Messaging and Event Processing)

| ID | Concept | Practical Application in Phase 05 |
| :--- | :--- | :--- |
| LO-01 | At-least-once delivery vs. exactly-once side effects | Standard SQS-style redelivery paired with consumer `IdempotencyLedger` |
| LO-02 | Visibility timeout & ACK lifecycle | Consumer crash before ACK triggers automatic redelivery after visibility expires |
| LO-03 | Bounded retries & Dead-Letter Queue (DLQ) | Messages failing >= `max_receive_count` route automatically to DLQ without infinite loops |
| LO-04 | Poison-message isolation | Malformed payloads fail fast to DLQ while healthy messages continue processing |
| LO-05 | Safe DLQ replay | Replaying DLQ messages honors idempotency for already-applied keys and executes repaired events once |
| LO-06 | Queue vs. Topic vs. Event Bus trade-offs | Selecting SQS + DLQ over full SNS/EventBridge stack when only one consumer group is required |

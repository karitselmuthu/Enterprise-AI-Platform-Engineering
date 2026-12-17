# Learning Objectives — Phase 04 (State and Agent Memory Management)

| ID | Concept | Practical Application in Phase 04 |
| :--- | :--- | :--- |
| LO-01 | Durable state vs. contextual memory | Separate `StateService` (checkpoints, optimistic version) and `MemoryService` (session facts, retention) |
| LO-02 | Optimistic concurrency control | Reject stale writes (`expected_version` mismatch -> `409 VERSION_CONFLICT`) |
| LO-03 | Data isolation & privacy | Partition keys (`tenant_id`), cross-tenant header verification (`403`), and automatic secret redaction |
| LO-04 | Retention & TTL expiration | Per-record `ttl_seconds` -> `expires_at` enforcement on reads plus `POST /retention/sweep` |
| LO-05 | Deletion & right to erasure | Single-key delete and full session purge (`DELETE /memory/{tenant_id}/{session_id}`) |
| LO-06 | Storage recovery & failover | Reconstruct state from primary SQLite/DynamoDB store or activate standby storage replica |

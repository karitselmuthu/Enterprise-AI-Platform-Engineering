# Edge Cases — Phase 04 (State and Agent Memory Management)

| Case | Trigger | Observed Behavior |
| :--- | :--- | :--- |
| Stale optimistic lock | Concurrent update passes outdated `expected_version` | Rejected cleanly (`409 VERSION_CONFLICT`); stored version unchanged |
| Min / Max TTL boundaries | `ttl_seconds=1` and `ttl_seconds=2592000` accepted; `> 2592000` rejected | Valid boundaries succeed (`200`); excess rejected (`422 TTL_LIMIT_EXCEEDED`) |
| Session memory cap | Adding entry beyond `STATE_MAX_RECORDS_PER_SESSION` | Returns `429 SESSION_MEMORY_LIMIT` cleanly |
| Missing or expired key | Reading deleted or expired state/memory key | Returns `404 RECORD_NOT_FOUND` |
| Extra body fields | Request body contains undeclared JSON keys | Rejected cleanly by Pydantic (`422`) |

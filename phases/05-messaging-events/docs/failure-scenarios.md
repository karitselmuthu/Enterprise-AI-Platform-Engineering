# Failure Scenarios — Phase 05 (Messaging and Event Processing)

| Failure ID | Injected Fault | Outcome |
| :--- | :--- | :--- |
| FI-501 | Consumer crash before `DeleteMessage` ACK | Message stays inflight until visibility expires -> redelivered -> idempotent skip |
| FI-502 | Persistent transient errors >= `max_receive_count` (`3`) | Redriven to DLQ automatically (`dlq_depth` increments) |
| FI-503 | Poison/malformed message | Quarantined immediately to DLQ (`MOVED_TO_DLQ`) |
| FI-504 | Primary consumer worker down | Routes to standby worker (`standby-consumer`, `failover_used=true`) |
| FI-505 | Broker unavailable | `/ready` returns `503`; publish/consume return `503 BROKER_UNAVAILABLE` |
| FI-506 | Invalid YAML/env overrides | Fails startup immediately with `MessagingConfigError` |

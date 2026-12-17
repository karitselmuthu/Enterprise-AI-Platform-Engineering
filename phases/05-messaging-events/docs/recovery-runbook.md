# Recovery Runbook — Phase 05 (Messaging and Event Processing)

1. **Inspect Dead-Letter Queue (`DLQ`):** Call `GET /dlq` or `GET /metrics` (`dlq_depth`) to view failed/poison payloads and failure reasons.
2. **Fix Downstream Dependency & Replay:** Once the root fault is resolved, call `POST /dlq/replay` (`clear_faults=true` in test mode) to re-enqueue items cleanly, then call `POST /messages/consume`.
3. **Recover Crashed Consumers:** If a worker crashed mid-batch (`inflight_depth > 0`), let `visibility_timeout_seconds` elapse (or call `POST /queue/expire-visibility` locally) and trigger `POST /messages/consume`; `IdempotencyLedger` prevents double execution.
4. **Restore Broker Connectivity:** Re-enable broker and confirm `GET /ready` returns `200`.

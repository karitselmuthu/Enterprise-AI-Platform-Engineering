# Failover Strategy — Phase 09

1. **Model Planner Outage (`B-08`):** Phase 09 surfaces planner `503` cleanly without corrupting tool state; when connected to Phase 08 `ModelRouter`, primary model outages fail over transparently to `balanced-std` so agent tasks finish reliably.
2. **Transient Tool Retries:** Retryable tool failures (`TOOL_TIMEOUT`, `MALFORMED_TOOL_OUTPUT`) retry up to `max_tool_retries` (`1`) before transitioning the run safely to `FAILED`.
3. **Consequential Action Quarantine:** Interrupting an `AWAITING_APPROVAL` run saves `pending_action` intact and guarantees zero consequential mutations execute unintentionally.

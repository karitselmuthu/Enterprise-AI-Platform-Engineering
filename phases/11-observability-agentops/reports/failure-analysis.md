# Failure Analysis — Phase 11 (`11-observability-agentops`)

- Simulated exporter outage sets `/ready` to `buffering`, holds new traces in the bounded buffer, and counts overflow drops (`dropped_count == 2` at `buffer_max_events == 10` for `12` spans) without failing evaluation requests.
- Unregistered prompt versions fail with `400 UNKNOWN_PROMPT_VERSION`, and low-quality outputs trigger `regression_detected = true`.

# Edge Cases — Phase 11 (`11-observability-agentops`)

- Buffer saturation drops overflow spans cleanly (`dropped_count`) while keeping `buffered_count == buffer_max_events`.
- Blank or unknown `prompt_version` values return HTTP `400` explicitly without corrupting evaluation averages.
- Nested dictionaries containing emails, SSNs, or secret tokens are scrubbed recursively before storage.

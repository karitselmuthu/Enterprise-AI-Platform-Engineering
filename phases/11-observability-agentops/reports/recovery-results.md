# Recovery Results — Phase 11 (`11-observability-agentops`)

- `test_buffered_spans_flush_cleanly_upon_exporter_restoration`: Buffered `3` spans during simulated outage (`buffered_count == 3`), toggled outage off, verified `flushed_count == 3`, `exported_count == 3`, `buffered_count == 0`, and `/ready == "ready"`.

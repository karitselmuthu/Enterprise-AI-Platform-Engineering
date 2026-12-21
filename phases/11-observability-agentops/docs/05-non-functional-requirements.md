# Step 04 — Non-Functional Requirements (`11-observability-agentops`)

| ID | Target | Metric |
|---|---|---|
| `NFR-11-001` | Telemetry ingestion P95 latency | `< 15.0 ms` locally |
| `NFR-11-002` | Privacy & security | Zero unredacted tokens/PII stored in trace payloads |
| `NFR-11-003` | Quality gate | Baseline evaluation threshold `>= 0.75` (`min_eval_score`) |
| `NFR-11-004` | Exporter resilience | Bounded buffer (`max 1000 events`) preserves traces during exporter outage and flushes cleanly |
| `NFR-11-005` | Resource budget | Container cap `256 MB` RAM / `0.5` CPU |

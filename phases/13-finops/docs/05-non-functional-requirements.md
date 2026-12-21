# Step 04 — Non-Functional Requirements (`13-finops`)

| ID | Target | Metric |
|---|---|---|
| `NFR-13-001` | Cost recording P95 latency | `< 15.0 ms` locally |
| `NFR-13-002` | Tag attribution completeness | `100%` of accepted records carry `tenant_id`, `workload`, `environment` |
| `NFR-13-003` | Budget threshold alerting | Deterministic `WARNING` at `80%` and `EXCEEDED` over `100%` |
| `NFR-13-004` | Resource budget | Container cap `256 MB` RAM / `0.5` CPU |

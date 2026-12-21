# Step 01 — Scope (`11-observability-agentops`)

- **In Scope:** Correlated structured trace/log ingestion, telemetry sanitization (zero secrets/PII), metric aggregation (counts, latency P95), prompt registry versioning, quality evaluation & regression gates, buffered exporter outage resilience, and LocalStack CloudWatch/X-Ray Terraform provisioning.
- **Out of Scope:** Cross-layer telemetry collection from all 13 phases simultaneously (deferred to Gate D / Phase 14) and SaaS third-party APM agents.

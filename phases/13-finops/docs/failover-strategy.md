# Failover Strategy — Phase 13 (`13-finops`)

- **Read-Preserving Degradation:** When the usage write collector goes unavailable (`503`), read queries for existing tenant budget evaluations (`GET /finops/budgets/{tenant_id}`) remain available so throttling/downsizing signals continue operating.

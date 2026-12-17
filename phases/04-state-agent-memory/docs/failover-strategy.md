# Failover Strategy — Phase 04 (State and Agent Memory Management)

1. **Replica Failover (`STATE_FAILOVER_ENABLED=true`):** When the primary SQLite/DynamoDB backend becomes unavailable (`set_primary_available(False)`), reads and writes automatically fail over to the standby mirror (`failover_active=true`) while `/ready` remains `200`.
2. **Fail-Closed Outage:** When both primary and standby are unavailable (or failover is disabled while primary is down), `/ready` flips to `503` and requests fail cleanly with `503 STORAGE_UNAVAILABLE`.
3. **Cloud Managed Failover (DynamoDB):** Terraform enables Point-in-Time Recovery (`PITR`), encryption at rest, and DynamoDB TTL for managed durability.

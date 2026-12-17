# Failure Analysis — Phase 04 (State and Agent Memory Management)

| Fault Scenario | Observed Behavior | Resolution / Safeguard |
| :--- | :--- | :--- |
| Stale `expected_version` concurrent write | Rejected cleanly with `409 VERSION_CONFLICT`; version stayed at `2` | Optimistic CAS condition prevents silent lost updates |
| Single injected write error | Failed before commit (`503 STORAGE_UNAVAILABLE`), then subsequent write succeeded cleanly | Fault-safe transaction isolation |
| Full storage outage (primary & standby unavailable) | `/ready` flipped to `503`; reads & writes returned `503 STORAGE_UNAVAILABLE` | Downstream callers receive controlled 503 instead of hangs |
| Cross-tenant header spoof (`X-Tenant-ID` mismatch) | Rejected with `403 TENANT_ISOLATION_VIOLATION` | Tenant boundary enforced before storage access |
| Exceeding session cap / max TTL | Returned `429 SESSION_MEMORY_LIMIT` and `422 TTL_LIMIT_EXCEEDED` | Bounded retention and session quota protections |

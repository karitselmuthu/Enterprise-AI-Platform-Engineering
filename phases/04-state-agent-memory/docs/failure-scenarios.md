# Failure Scenarios — Phase 04 (State and Agent Memory Management)

| Failure ID | Injected Fault | Outcome |
| :--- | :--- | :--- |
| FI-401 | Single injected write failure (`set_fail_next_write(True)`) | Write fails before commit (`503 STORAGE_UNAVAILABLE`), preserving prior state cleanly |
| FI-402 | Full outage (primary + standby unavailable) | `/ready` returns `503`; reads & writes return `503 STORAGE_UNAVAILABLE` |
| FI-403 | Stale concurrent update | Rejected with `409 VERSION_CONFLICT` |
| FI-404 | Cross-tenant header spoof (`X-Tenant-ID` mismatch) | Rejected with `403 TENANT_ISOLATION_VIOLATION` |
| FI-405 | Invalid YAML/env settings | Raises `StateConfigError` fail-fast on startup |

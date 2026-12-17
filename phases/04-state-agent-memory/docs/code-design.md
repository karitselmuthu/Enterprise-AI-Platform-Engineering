# Code Design — Phase 04 (State and Agent Memory Management)

## Data Ownership & Error Paths
- `handlers/storage_backend.py` owns atomic persistence, optimistic `version` compare-and-set, TTL timestamp filtering, simulated availability/write faults, standby mirror writes, and `boto3` DynamoDB translation.
- `application/state_service.py` enforces tenant header match (`403 TENANT_ISOLATION_VIOLATION`), delegates conditional state writes (`409 VERSION_CONFLICT` on mismatch), and serves restart-safe reads (`get_state` reads from disk WAL or standby replica).
- `application/memory_service.py` enforces `max_records_per_session`, redacts sensitive keys (`[REDACTED]`) before saving, filters by `memory_type`, and implements `sweep_expired` + `purge_session`.
- `application/router.py` exposes FastAPI routes with Swagger examples and clear mutation/fault warnings.

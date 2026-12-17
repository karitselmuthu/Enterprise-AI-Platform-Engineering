# Test Scenarios — Phase 04 (State and Agent Memory Management)

| ID | Category | Scenario | Expected Behavior |
| :--- | :--- | :--- | :--- |
| ST-01 | CRUD & Restart | Save state checkpoint -> restart app -> read state | Exact data and `version` restored from SQLite WAL |
| ST-02 | Concurrency | Update state with stale `expected_version` | Rejected with `409 VERSION_CONFLICT` |
| ST-03 | Retention & TTL | Short `ttl_seconds=1` + `POST /retention/sweep` | Expired state/memory purged; `GET` returns `404` |
| ST-04 | Memory Privacy | Store `api_key` in memory content | Stored & returned as `[REDACTED]`; unredacted secret never logged |
| ST-05 | Erasure & Isolation | `DELETE /memory/...` & mismatched `X-Tenant-ID` | Session purged cleanly; cross-tenant denied (`403`) |
| ST-06 | Failover | Primary storage disabled | Standby replica serves `/ready=200` and state reads |
| ST-07 | Boundary B-03 | Phase 03 pause -> Phase 04 save -> restart -> resume | Resumes strictly at `next_step_index=2` and completes `SUCCEEDED` |

# Non-Functional Requirements — Phase 04 (State and Agent Memory Management)

| ID | Category | Target | Validation Method |
| :--- | :--- | :--- | :--- |
| NFR-001 | Read/Write Latency | P95 local state put/get <= 50 ms | Automated performance test (50 put+get cycles) |
| NFR-002 | Durability | Zero state loss across orchestrator/app restart with SQLite WAL file | Recovery + B-03 boundary tests |
| NFR-003 | Consistency | 100% rejection of stale concurrent writes when `expected_version` mismatches | Edge-case & failure-injection concurrency tests |
| NFR-004 | Retention | Max configurable TTL <= `2592000` seconds (30 days); expired records unreachable | Negative & retention tests |
| NFR-005 | Privacy | 0 unredacted sensitive keys (`token`, `secret`, `password`, `api_key`) stored in memory or logs | Security test suite |
| NFR-006 | Memory Cap | Container runs inside `256m` RAM / `0.5` CPU cap on 8 GB Mac | `docker-compose.yaml` limits |

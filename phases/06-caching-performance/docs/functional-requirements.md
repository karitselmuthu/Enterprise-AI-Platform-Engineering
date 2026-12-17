# Functional Requirements — Phase 06 (Caching and Performance Optimization)

| ID | Requirement | Acceptance Condition |
| :--- | :--- | :--- |
| FR-001 | Execute deterministic origin workload | Uncached reads take configurable origin delay (`~15 ms`) and increment `origin_calls` |
| FR-002 | Cache-Aside hit & miss handling | First read misses and populates cache; subsequent read within TTL hits (`cache_hit=true`, `origin_calls` unchanged) |
| FR-003 | Configurable TTL expiration | Entries past `ttl_seconds` expire automatically and refresh from origin on next read |
| FR-004 | Bounded LRU eviction | Exceeding `max_entries` evicts least-recently-used entry cleanly |
| FR-005 | Explicit invalidation & write-update refresh | `DELETE` / `POST /cache/invalidate` clears keys/tenants; origin update invalidates cached copies |
| FR-006 | Single-flight stampede protection | Concurrent cold misses on the same key trigger at most 1 origin call when coalescing is enabled |
| FR-007 | Fail-open outage fallback | When cache is unavailable (`available=false`), reads fall back to origin (`cache_fallback=true`, `200 OK`) |
| FR-008 | Baseline vs. cached toggle | `use_cache=false` (or `CACHE_ENABLED=false`) forces origin reads for baseline benchmarking |
| FR-009 | Latency & hit-rate metrics | `GET /metrics` returns `hits`, `misses`, `hit_rate`, `evictions`, `origin_calls`, and `fallbacks` |

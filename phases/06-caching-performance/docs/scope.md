# Scope — Phase 06 (Caching and Performance Optimization)

## In Scope
- Cache-Aside lookup/population over a deterministic simulated origin workload (`workload.py`).
- Bounded LRU capacity (`max_entries`) + TTL expiration (`ttl_seconds`) + tenant-namespaced cache keys (`<tenant_id>:<namespace>:<resource_key>`).
- Explicit write-through/post-write invalidation (`invalidate_key`, `invalidate_tenant`) and conditional version validation (`version` freshness check).
- Single-flight per-key coalescing lock to mitigate cache stampedes on concurrent misses.
- Fail-open fallback to the origin workload when the cache layer suffers an injected outage.
- Baseline (uncached) vs. cached comparative benchmark (`scripts/benchmark.sh`) + Boundary **B-06 (`04 + 06`)** and **Gate B (`03–06`)**.

## Out of Scope
- Semantic/embedding similarity caching (deferred to Phases 07–08).
- Running a separate heavy ElastiCache cluster locally (evaluated in Step 06 `ADR-001`; LocalStack Community lacks `elasticache`, so `dynamodb,ssm,logs` serve only their real backing/config/logging roles).

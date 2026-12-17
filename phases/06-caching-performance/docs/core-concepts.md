# Core Concepts — Phase 06 (Caching and Performance Optimization)

1. **Cache-Aside (Lazy Loading):** Application checks cache first; on miss, reads from origin, stores in cache with TTL, and returns result.
2. **Tenant-Scoped Cache Keys:** Prefixing keys with `tenant_id` eliminates cross-tenant cache poisoning/leakage.
3. **Invalidation & Freshness:** Mutating origin data invalidates (`DELETE`) or refreshes (`version` bump) cached copies so stale values are never served past policy bounds.
4. **Cache Stampede (Thundering Herd):** When many callers simultaneously miss on the same key, single-flight coalescing ensures only one caller queries origin while peers await the populated entry.
5. **Fail-Open Availability:** A cache outage must degrade gracefully to direct origin reads—never turning a fast performance layer into a single point of failure.

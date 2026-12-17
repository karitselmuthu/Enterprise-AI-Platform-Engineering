# Cache Lifecycle — Phase 06 (Caching and Performance Optimization)

1. **Cache Hit:** Lookup checks `<tenant_id>:<namespace>:<resource_key>`. If present and `expires_at > now`, moves key to MRU position and returns in `< 1 ms` without calling origin.
2. **Cache Miss & Population:** Missing or expired entries pass through a per-key single-flight lock (`_inflight_locks[key]`). Exactly one caller invokes the origin workload (`~15 ms`), stores `(value, origin_version, expires_at)` (evicting LRU if `len >= max_entries`), and returns. Concurrent peers wait for that flight and read the populated entry (`stampede` prevented).
3. **Invalidation & Refresh:** Updating an origin record (`PUT /workload/origin`) bumps `origin_version` and invalidates the cache key so the next read fetches fresh state cleanly.
4. **Outage Fail-Open Fallback:** When `cache_available=false` or a cache internal error occurs, `fail_open_on_cache_error=true` routes requests directly to the origin (`cache_fallback=true`, HTTP `200`) rather than failing callers.

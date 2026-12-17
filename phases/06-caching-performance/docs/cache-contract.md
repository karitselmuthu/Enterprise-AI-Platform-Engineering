# Cache Contract — Phase 06 (Caching and Performance Optimization)

- **Key Format:** `{tenant_id}:{namespace}:{resource_key}` (`^[a-zA-Z0-9_.:-]+$`, rejecting whitespace/control chars).
- **Read Endpoint (`POST /workload/read`):**
  - Request: `tenant_id`, `namespace`, `resource_key`, `use_cache` (bool), `ttl_seconds` (optional override).
  - Response: `cache_key`, `value`, `origin_version`, `cache_hit` (bool), `cache_fallback` (bool), `latency_ms` (float).
- **Origin Write (`PUT /workload/origin`):**
  - Updates deterministic origin record (bumping `origin_version`) and automatically invalidates matching cache key unless `skip_invalidation=true` (used intentionally for stale-data failure injection).
- **Invalidation (`POST /cache/invalidate`):**
  - Removes either single `(tenant_id, namespace, resource_key)` or entire tenant prefix (`all_for_tenant=true`).

# Code Design — Phase 06 (Caching and Performance Optimization)

- `application/workload.py` owns the deterministic origin dataset (`OriginRecord`: `value`, `version`, `updated_at`), simulates configurable read latency (`origin_delay_ms = 15.0`), and increments `origin_calls` cleanly on every origin read.
- `application/cache_service.py` implements `OrderedDict` LRU capacity eviction, per-entry `expires_at` checks, per-key `threading.Lock` single-flight coalescing so concurrent cold misses execute origin once, tenant/key invalidation, and `available` outage simulation for fail-open origin fallback.
- `application/router.py` pairs `cache_service` + `workload` behind `/workload/read`, `/workload/origin`, `/cache/invalidate`, `/cache/toggle`, and `/metrics`.

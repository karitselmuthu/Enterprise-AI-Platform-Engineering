# Recovery Results — Phase 06

- **Outage restoration (`test_cache_restoration.py`):** Toggling `/cache/toggle` from `available: false` back to `available: true` restored `/ready` check `cache: ok`, re-warmed the key on the first post-recovery miss (`cache_fallback: false`), and served subsequent reads from cache (`cache_hit: true`).
- **Stale cache recovery (`test_outage_and_stale.py` & `B-06`):** Calling `POST /cache/invalidate` purged stale `v1` entries (`removed_count: 1`) so the next read transparently refreshed `v2` from origin / Phase 04 state.
- **Expiration & eviction recovery (`test_ttl_lru_and_stampede.py`):** Expired keys (`0.05s` TTL) and LRU-evicted keys (`max_entries=2`) refreshed automatically on subsequent access with exact metric counters (`expirations`, `evictions`).

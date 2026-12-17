# Edge Cases — Phase 06 Caching and Performance Optimization

1. **Zero or expired TTL read:** Requests with expired entries (`expires_at <= time.monotonic()`) purge the entry lazily inside `_lookup`, increment `expirations`, and refresh synchronously from origin.
2. **Capacity pressure / LRU eviction:** When `len(_entries) >= max_entries`, writing a new key pops the oldest untouched key (`OrderedDict.popitem(last=False)`) and increments `evictions`, keeping heap memory bounded.
3. **Concurrent cold-key misses (cache stampede):** Without coordination, 8 concurrent threads missing the same cold key trigger 8 origin calls. With `singleflight_enabled=true`, a per-key `Lock` serializes cold misses so thread 1 populates the cache and threads 2–8 observe a cache hit in `second_check`.
4. **Cross-tenant identical resource names:** Prefixing every key as `{tenant_id}:{namespace}:{resource_key}` prevents `tenant-beta` from reading or purging `tenant-alpha`'s cached payloads.
5. **Uncached baseline comparison (`use_cache=false`):** Bypasses cache lookup and population entirely without incrementing cache hit/miss counters, giving an uncontaminated origin timing baseline.

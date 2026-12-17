# Test Scenarios Catalogue — Phase 06

| Scenario ID | Category | Condition | Expected Outcome | Test File |
| :--- | :--- | :--- | :--- | :--- |
| `SC-01` | Unit | Default & invalid `CACHE_*` settings + SSM parse | Invalid raises `CacheConfigError`; SSM parses float | `tests/unit/test_settings_and_ssm.py` |
| `SC-02` | Integration | Cold miss -> warm hit across valid fixture keys | First `cache_hit: false`, second `cache_hit: true` | `tests/integration/test_cache_workload_api.py` |
| `SC-03` | Integration | `PUT /workload/origin` with invalidation | Version `1 -> 2`, cached entry purged & refreshed | `tests/integration/test_cache_workload_api.py` |
| `SC-04` | Negative | Traversal `tenant_id`, zero/oversized TTL, blank key | HTTP `422` (`RESOURCE_KEY_REQUIRED` / Pydantic) | `tests/negative/test_invalid_inputs.py` |
| `SC-05` | Edge Case | TTL expiry (`0.05s`) & LRU capacity (`max_entries=2`) | Expired entry refreshes; LRU victim evicted cleanly | `tests/edge_cases/test_ttl_lru_and_stampede.py` |
| `SC-06` | Edge Case | 8 concurrent reads against one cold key | Single-flight collapses to `1` origin call, `7` hits | `tests/edge_cases/test_ttl_lru_and_stampede.py` |
| `SC-07` | Failure Inj. | Cache unavailable + `CACHE_FAIL_OPEN=false` | `503 CACHE_UNAVAILABLE`; `/ready` returns `503` | `tests/failure_injection/test_outage_and_stale.py` |
| `SC-08` | Failure Inj. | `PUT /workload/origin` with `skip_invalidation=true` | Stale v1 served until `/cache/invalidate` purge | `tests/failure_injection/test_outage_and_stale.py` |
| `SC-09` | Failover | Cache outage with `CACHE_FAIL_OPEN=true` | Serves v1 from origin (`cache_fallback: true`) | `tests/failover/test_origin_fallback.py` |
| `SC-10` | Recovery | Cache restored (`available: true`) after outage | Miss re-warms cache; subsequent reads hit again | `tests/recovery/test_cache_restoration.py` |
| `SC-11` | Performance | Uncached baseline vs. cached hot-key reads | Warm p95 `< 5 ms`, hit rate `>= 80%`, speedup `>= 3x` | `tests/performance/test_baseline_vs_cached.py` |
| `SC-12` | Security | Cross-tenant identical resource key + tenant purge | Tenant keys & purges isolated (`tenant:ns:key`) | `tests/security/test_tenant_key_isolation.py` |

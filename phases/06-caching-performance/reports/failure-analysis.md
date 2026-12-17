# Failure Analysis — Phase 06

| Scenario | Test Verification | Observed Outcome | Resolution / Safeguard |
| :--- | :--- | :--- | :--- |
| Cache outage (`CACHE_FAIL_OPEN=true`) | `test_origin_fallback.py` | Serves directly from origin (`cache_fallback: true`), increments `fallbacks`, `/ready` stays `200` (`degraded_fail_open`) | Transparent continuity while origin remains healthy |
| Cache outage (`CACHE_FAIL_OPEN=false`) | `test_outage_and_stale.py` | Returns HTTP `503 CACHE_UNAVAILABLE` and `/ready` returns `503` | Protects origin database against unbounded miss flood when configured fail-closed |
| Skipped invalidation (`skip_invalidation=true`) | `test_outage_and_stale.py` | Cache serves stale `version=1` despite origin `version=2` until manual `/cache/invalidate` | Explicit `PUT /workload/origin` defaults `skip_invalidation=false` |
| Cold-key stampede (8 concurrent readers) | `test_ttl_lru_and_stampede.py` | Single-flight per-key lock serializes fetch (`origin_calls == 1`, `hits == 7`) | Double-checked `_lookup()` inside key lock |
| Invalid config/inputs | `test_invalid_inputs.py`, `test_settings_and_ssm.py` | `CacheConfigError` at load time; HTTP `422` on traversal/oversized TTL/missing key | Fail-fast schema validation |

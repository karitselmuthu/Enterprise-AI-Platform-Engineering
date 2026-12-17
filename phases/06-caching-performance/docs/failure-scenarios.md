# Failure Scenarios — Phase 06

| Failure ID | Injected Fault | Mode / Env | Observed System Behavior |
| :--- | :--- | :--- | :--- |
| `FI-01` | Cache outage (`available=false`) | `CACHE_FAIL_OPEN=true` | Reads bypass broken cache directly to origin (`cache_fallback: true`), `fallbacks` increments, `/ready` reports `degraded_fail_open`. |
| `FI-02` | Cache outage (`available=false`) | `CACHE_FAIL_OPEN=false` | Reads fail closed with HTTP `503 CACHE_UNAVAILABLE`; `/ready` flips to `503 not_ready`. |
| `FI-03` | Stale entry hazard | `skip_invalidation=true` | Origin advances to `version=2` while cache keeps serving `version=1` until TTL expires or `POST /cache/invalidate` purges the key. |
| `FI-04` | Invalid startup configuration | `CACHE_PORT=99999` / `CACHE_MAX_ENTRIES=0` | `load_cache_settings()` fails fast with `CacheConfigError` before serving requests. |
| `FI-05` | Oversized TTL or unsafe key | `ttl_seconds > 86400` or `../escape` | Rejected cleanly with HTTP `422` without touching cache or origin. |

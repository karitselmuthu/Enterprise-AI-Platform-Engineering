# Failover Strategy — Phase 06

1. **Primary Cache Path (`memory-lru` locally / ElastiCache Valkey on AWS):** Serves sub-millisecond reads for repeated keys within `default_ttl_seconds`.
2. **Degraded Fail-Open Origin Fallback:** When cache health flips unavailable (`CACHE_FAIL_OPEN=true`), reads bypass the cache cleanly and query the origin directly (`cache_fallback: true`, `fallbacks` counter incremented), trading higher latency (~15–20 ms) for uninterrupted correctness.
3. **Origin-Protected Fail-Closed Mode:** For strict origin protection under traffic surges where uncached fan-out could overload the backing database, set `CACHE_FAIL_OPEN=false` so `/ready` returns `503` and reads shed cleanly with `503 CACHE_UNAVAILABLE`.
4. **SSM Config Independence:** Cache runtime uses local `performance-targets.yaml` defaults cleanly when LocalStack SSM is not active, preventing startup coupling when running standalone Python tests.

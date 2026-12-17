# Recovery Runbook — Phase 06

## 1. Recovering from Cache Outage
1. Verify health & readiness: `curl -s http://127.0.0.1:8006/ready | python3 -m json.tool`.
2. Restore cache availability (locally via `POST /cache/toggle` with `{"available": true}`, or verify ElastiCache endpoint connectivity on AWS).
3. Confirm `/ready` returns `{"status": "ready", "checks": {"cache": "ok"}}`.
4. Send a sample `POST /workload/read` (expect miss re-warming the key), followed by a second read verifying `cache_hit: true`.

## 2. Clearing Stale Data After Missed Write Invalidation
1. Invalidate the affected resource key via `POST /cache/invalidate` with `tenant_id`, `namespace`, and `resource_key` (or `"all_for_tenant": true` for bulk tenant flush).
2. Re-read `POST /workload/read` and verify `origin_version` matches the backing origin version.

## 3. Recovering Invalid Startup Configuration
1. Fix malformed `CACHE_*` environment variables (ensure `1 <= CACHE_PORT <= 65535`, `CACHE_MAX_ENTRIES > 0`, `CACHE_DEFAULT_TTL_SECONDS <= CACHE_MAX_TTL_SECONDS`).
2. Restart the service and re-run `./phases/06-caching-performance/scripts/validate.sh`.

# Local Testing Guide — Phase 06 (Caching and Performance Optimization)

Standalone instructions and **input parameter reference** for testing Phase 06 on an **8 GB RAM Mac**.

> **Important Swagger UI order:**
> 1. Run `GET /health` and `GET /ready`.
> 2. Measure uncached baseline via `POST /workload/read` with `"use_cache": false` (`~15 ms`), then call twice with `"use_cache": true` (`cache_hit: false` first, then `cache_hit: true`, `< 1 ms`).
> 3. Test invalidation safely via `PUT /workload/origin` (`"skip_invalidation": false`), then inspect `GET /metrics`.
> 4. If testing cache outage via `POST /cache/toggle` (`"available": false`), remember to set `"available": true` afterward.

---

## 1. Input Parameters & Sample Test Values

### `POST /workload/read` (`ReadWorkloadRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id` | `string` | **Yes** | `^[a-zA-Z0-9_-]+$` (`1–64` chars) | `"acme-fin"` |
| `namespace` | `string` | No (`"policy"`) | `^[a-zA-Z0-9_.:-]+$` (`1–64` chars) | `"policy"` |
| `resource_key` | `string` | **Yes** | `^[a-zA-Z0-9_.:-]+$` (`1–128` chars) | `"sla-tier-gold"` |
| `use_cache` | `bool` | No (`true`) | `false` measures uncached origin baseline | `true` |
| `ttl_seconds` | `float \| null` | No (`60.0`) | `> 0.0` up to `86400.0` | `60.0` |

### `PUT /workload/origin` (`OriginUpdateRequest`)

| Field | Type | Required | Allowed Values / Bounds | Sample Value |
| :--- | :--- | :---: | :--- | :--- |
| `tenant_id`, `namespace`, `resource_key` | `string` | **Yes** | Valid key segments | `"acme-fin"`, `"policy"`, `"sla-tier-gold"` |
| `value` | `object` | **Yes** | Updated JSON payload | `{"tier": "gold-v2"}` |
| `skip_invalidation` | `bool` | No (`false`) | `true` injects stale-cache behavior | `false` |

### Environment Variable Overrides (`.env` / shell)

| Variable | Default | Purpose | Fault Test Example |
| :--- | :---: | :--- | :--- |
| `CACHE_PORT` | `8006` | Uvicorn listening port | `99999` -> `CacheConfigError` |
| `CACHE_ENABLED` | `true` | Global cache enable switch | `false` -> baseline uncached mode |
| `CACHE_MAX_ENTRIES` | `256` | Max LRU capacity | `2` -> tests LRU eviction |
| `CACHE_ORIGIN_DELAY_MS` | `15.0` | Origin read latency baseline | `5.0` |
| `CACHE_FAIL_OPEN` | `true` | Fallback on cache outage | `false` -> `503 CACHE_UNAVAILABLE` |

---

## 2. Local Python, Swagger UI & Comparative Benchmark

```bash
./phases/06-caching-performance/scripts/smoke-test.sh
./phases/06-caching-performance/scripts/benchmark.sh
./phases/06-caching-performance/scripts/run-local.sh
```

Open **`http://127.0.0.1:8006/docs`** in Chrome.

## 3. Automated Validation, Boundary B-06 / Gate B & DevSecOps Scans

```bash
./phases/06-caching-performance/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 06-caching-performance
```

## 4. Docker / Colima & LocalStack (`dynamodb,ssm,logs`)

Note: ElastiCache is not in LocalStack Community; LocalStack runs origin table (`dynamodb`), TTL config (`ssm`), and telemetry (`logs`) while local Docker tests the cache service cleanly (`256m` cap).

```bash
make colima-start
./phases/06-caching-performance/scripts/run-docker.sh
curl -s http://localhost:8006/ready | python3 -m json.tool
make container-scan PHASE=06-caching-performance
PLATFORM_ENV=docker ./phases/06-caching-performance/scripts/destroy.sh
make colima-stop
```

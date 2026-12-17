# Folder Structure — Phase 06 (Caching and Performance Optimization)

| Path | Responsibility |
| :--- | :--- |
| `config/performance-targets.yaml` | LRU size, TTL bounds, origin latency baseline, and speedup targets |
| `src/config/settings.py` | Fail-fast YAML & `CACHE_*` env configuration (`CacheSettings` / `PhaseSettings`) |
| `src/application/models.py` | Request/response models with Swagger `json_schema_extra` examples |
| `src/application/workload.py` | Deterministic origin read/write workload (`~15 ms` read baseline + versioned origin records) |
| `src/application/cache_service.py` | Bounded LRU + TTL cache, single-flight coalescer, invalidation, fail-open fallback |
| `src/handlers/ssm_config_adapter.py` | `boto3` SSM/DynamoDB helper aligned with LocalStack `dynamodb,ssm,logs` |
| `src/application/router.py` & `main.py` | FastAPI control plane & benchmark endpoints on port `8006` |
| `scripts/benchmark.sh` | Repeatable uncached baseline vs. cached latency/hit-rate comparison |
| `fixtures/` & `tests/` | Hot/repeated keys, changing values, TTL bounds, and 9 test suites + `B-06` & `Gate B` |

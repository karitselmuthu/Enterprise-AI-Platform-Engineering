# Development Sequence — Phase 06 (Caching and Performance Optimization)

| Order | Module | Purpose |
| :---: | :--- | :--- |
| 01 | `config/performance-targets.yaml` & `src/config/settings.py` | Cache limits, origin delay, fail-fast YAML loader |
| 02 | `src/application/models.py` | Typed read/write/invalidation contracts + Swagger examples |
| 03 | `src/application/workload.py` | Deterministic baseline origin store (`15 ms` read cost) |
| 04 | `src/application/cache_service.py` | LRU/TTL cache, single-flight coalescer, fail-open fallback |
| 05 | `src/handlers/ssm_config_adapter.py` | Optional `boto3` SSM/DynamoDB config/origin bridge |
| 06 | `src/application/router.py` & `main.py` | FastAPI control plane on port `8006` |

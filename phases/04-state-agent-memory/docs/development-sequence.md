# Development Sequence — Phase 04 (State and Agent Memory Management)

| Order | Module | Responsibility |
| :---: | :--- | :--- |
| 01 | `config/state-targets.yaml` & `src/config/settings.py` | Fail-fast YAML & `STATE_*` env configuration |
| 02 | `src/application/models.py` | Typed state/memory contracts + Swagger examples |
| 03 | `src/handlers/storage_backend.py` | SQLite WAL persistence, standby failover, redaction, DynamoDB adapter |
| 04 | `src/application/state_service.py` | Versioned durable state & isolation checks |
| 05 | `src/application/memory_service.py` | Redacted agent memory, TTL sweeps, session erasure |
| 06 | `src/application/router.py` & `main.py` | FastAPI control plane on port `8004` |

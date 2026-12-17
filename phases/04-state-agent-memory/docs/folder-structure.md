# Folder Structure — Phase 04 (State and Agent Memory Management)

| Path | Responsibility |
| :--- | :--- |
| `config/state-targets.yaml` | Storage paths, TTL bounds, concurrency/session limits, redaction keys, latency targets |
| `src/config/settings.py` | Fail-fast YAML + `STATE_*` env configuration loader (`StateSettings` / `PhaseSettings`) |
| `src/application/models.py` | Pydantic contracts (`StatePutRequest`, `MemoryPutRequest`, `StateRecord`, `MemoryEntry`, etc.) |
| `src/handlers/storage_backend.py` | Durable `SQLiteStateBackend`, standby replica failover, privacy redaction, and `DynamoDBAdapter` |
| `src/application/state_service.py` | Optimistic-locking durable state CRUD and tenant isolation logic |
| `src/application/memory_service.py` | Redacted session memory CRUD, retention sweeps, and explicit session erasure |
| `src/application/router.py` & `main.py` | FastAPI HTTP service on port `8004` with Swagger docs |
| `infrastructure/terraform/` & `localstack/` | Hardened DynamoDB table (`PITR`, `KMS`, `TTL`), CloudWatch Logs (`365d`), IAM, and compose |
| `fixtures/` & `tests/` | Valid, invalid, boundary, synthetic data and 9 test suites + Level-2 `B-03` boundary test |

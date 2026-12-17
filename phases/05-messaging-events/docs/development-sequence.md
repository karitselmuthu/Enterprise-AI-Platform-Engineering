# Development Sequence — Phase 05 (Messaging and Event Processing)

| Order | Module | Responsibility |
| :---: | :--- | :--- |
| 01 | `config/messaging-targets.yaml` & `src/config/settings.py` | Limits, retry budget, visibility timeout, fail-fast YAML loader |
| 02 | `src/application/models.py` | Request/response models with Swagger `json_schema_extra` examples |
| 03 | `src/handlers/queue_broker.py` | Queue broker, visibility lease expiration, redrive DLQ, `SQSAdapter` |
| 04 | `src/handlers/idempotency.py` | At-most-once business outcome ledger & payload redaction |
| 05 | `src/application/publisher.py` & `consumer.py` | Publish, idempotent consume, crash/poison simulation, DLQ replay |
| 06 | `src/application/router.py` & `main.py` | FastAPI endpoints on port `8005` |

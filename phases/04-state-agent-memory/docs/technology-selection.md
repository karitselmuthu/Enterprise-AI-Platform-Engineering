# Technology Selection — Phase 04 (State and Agent Memory Management)

| Capability | Local Implementation | Managed AWS & LocalStack Choice | Trade-off |
| :--- | :--- | :--- | :--- |
| Short-term state & agent memory store | Embedded Python `sqlite3` (WAL mode) with primary + standby replica | **Amazon DynamoDB** single-table schema (`PK`, `SK`, `ttl_epoch`, `version` condition) | DynamoDB gives sub-10ms key-value reads, native TTL expiry, and conditional writes without Postgres connection pools |
| Relational store comparison (RDS) | Evaluated and deferred (`ADR-001`) | Amazon RDS PostgreSQL | Unnecessary heavy container RAM (`> 512 MB`) on 8 GB Mac for key-scoped state & session memory |
| Control plane & validation | FastAPI + Pydantic v2 (`:8004`) | Lambda / ECS task handlers | Consistent Swagger UI, typed schemas, and clean boundary testing |
| Audit & retention logging | Shared JSON logger (`platform_shared.logging`) | Amazon CloudWatch Logs (`365` days retention) | Redacted logs without sensitive memory content |

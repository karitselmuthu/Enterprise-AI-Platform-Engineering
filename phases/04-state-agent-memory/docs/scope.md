# Scope — Phase 04 (State and Agent Memory Management)

## In Scope
- Separating short-term durable execution state (`StateRecord` with `version` optimistic concurrency) from contextual agent memory (`MemoryEntry` with retention categories).
- CRUD + expiration (TTL) + retention sweep + explicit deletion (`DELETE` single key and tenant/session erasure).
- Tenant boundary isolation checks and recursive redaction of sensitive keys (`token`, `secret`, `password`, `api_key`).
- Local durable storage (`sqlite3` WAL) + `boto3` DynamoDB adapter + LocalStack/Terraform (`dynamodb,logs`).
- Level-2 boundary verification (`B-03: 03 Workflow Orchestration + 04 State and Agent Memory`) proving pause/save/restart/resume recovery.

## Out of Scope
- Semantic vector search and RAG embeddings (Phase 07).
- Distributed caching invalidation (Phase 06) and asynchronous message queues (Phase 05).
- Heavyweight multi-container RDS Postgres runtime on an 8 GB Mac (evaluated and deferred in ADR-001).

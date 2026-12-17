# ADR-001: DynamoDB + Local SQLite WAL over RDS for Phase 04

## Status
Accepted

## Context
Phase 04 LocalStack lists `dynamodb, rds, logs`. We need durable state checkpoints (with optimistic locking), keyed session memory, native TTL expiration, tenant partitioning, and clean local execution within an 8 GB RAM Mac budget.

## Decision
Use **Amazon DynamoDB** (single-table PK/SK design with conditional `version` checks and native `ttl_epoch` attribute) as the canonical storage design, paired locally with a **zero-overhead durable SQLite WAL store** (`sqlite3`) plus a `DynamoDBAdapter` (`boto3`) for LocalStack/AWS. Defer RDS PostgreSQL until relational ad-hoc SQL joins or PGVector/analytics demand it.

## Alternatives Considered
1. **Amazon RDS PostgreSQL only:** Adds heavy local Postgres / RDS container memory overhead and requires custom background cron/pg_cron jobs for TTL expiration and schema migrations for semi-structured agent memory blobs.
2. **In-memory Python dict only:** Fails durability across process/orchestrator restarts (`B-03`).

## Consequences
- **Positive:** Fast disk durability on local Python without Docker RAM bloat, native DynamoDB TTL + conditional writes in Terraform/LocalStack (`dynamodb,logs`), and seamless pause/restart checkpoint recovery.
- **Trade-off:** Cross-session SQL aggregations are limited; queries are designed around `(tenant_id, state_key)` and `(tenant_id, session_id)` access patterns.

# Functional Requirements — Phase 04 (State and Agent Memory Management)

| ID | Requirement | Acceptance Condition |
| :--- | :--- | :--- |
| FR-001 | Create and update durable state records | `PUT /state/{tenant_id}/{state_key}` persists payload and increments `version` |
| FR-002 | Read durable state across restarts | `GET /state/{tenant_id}/{state_key}` loads persisted state from disk store on fresh app instance |
| FR-003 | Optimistic concurrency enforcement | Mismatched `expected_version` returns `409 VERSION_CONFLICT` without mutating stored version |
| FR-004 | Delete durable state | `DELETE /state/{tenant_id}/{state_key}` removes record cleanly |
| FR-005 | Create, read, and list agent memory entries | `PUT /memory/{tenant_id}/{session_id}` stores categorized memory; `GET` retrieves session entries |
| FR-006 | Retention & TTL expiration | Expired state or memory returns `404` on read (`EXPIRED` removed) and `POST /retention/sweep` purges expired items |
| FR-007 | Explicit session memory erasure | `DELETE /memory/{tenant_id}/{session_id}` purges all entries for that session |
| FR-008 | Tenant boundary isolation | Requests with mismatched `X-Tenant-ID` header return `403 TENANT_ISOLATION_VIOLATION` |
| FR-009 | Privacy redaction | Configured sensitive keys inside memory/logs are masked to `[REDACTED]` |
| FR-010 | Storage failover & health probes | `/ready` returns `503` if storage unavailable; standby replica activates cleanly when failover enabled |
| FR-011 | DynamoDB/LocalStack adapter | `DynamoDBAdapter` builds conditional `put_item`/`get_item`/`delete_item` calls aligned with Terraform schema |

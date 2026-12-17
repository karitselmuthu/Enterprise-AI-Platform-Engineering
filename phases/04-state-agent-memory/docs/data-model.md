# Data Model — Phase 04 (State and Agent Memory Management)

## Logical & DynamoDB Single-Table Schema

| Entity | Partition Key (`PK`) | Sort Key (`SK`) | Attributes |
| :--- | :--- | :--- | :--- |
| Short-term State | `STATE#<tenant_id>` | `<state_key>` | `data` (JSON), `version` (int), `expires_at` / `ttl_epoch`, `updated_at` |
| Agent Memory | `MEM#<tenant_id>#<session_id>` | `<memory_key>` | `memory_type` (`episodic` \| `semantic` \| `preference`), `content` (redacted JSON), `expires_at` / `ttl_epoch`, `updated_at` |

## Access Patterns
1. Get/Put/Delete state checkpoint by `(tenant_id, state_key)` with optional `expected_version`.
2. Upsert/Get/Delete memory entry by `(tenant_id, session_id, memory_key)`.
3. Query all non-expired memories for a session `(tenant_id, session_id)` optionally filtered by `memory_type`.
4. Sweep expired items across partitions or purge an entire session (`DELETE /memory/{tenant_id}/{session_id}`).

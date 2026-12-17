# Data Contracts — Phase 04 (State and Agent Memory Management)

- **State Primary Key:** `(tenant_id, state_key)` (DynamoDB PK `STATE#<tenant_id>`, SK `<state_key>`)
  - Fields: `tenant_id`, `state_key`, `data` (JSON object), `version` (int >= 1), `expires_at` (ISO UTC timestamp or null), `updated_at`
- **Memory Primary Key:** `(tenant_id, session_id, memory_key)` (DynamoDB PK `MEM#<tenant_id>#<session_id>`, SK `<memory_key>`)
  - Fields: `tenant_id`, `session_id`, `memory_key`, `memory_type` (`episodic` | `semantic` | `preference`), `content` (JSON object, redacted), `expires_at`, `updated_at`
- **Concurrency Error:** `409 {"error_code": "VERSION_CONFLICT", "message": ...}`
- **Isolation Error:** `403 {"error_code": "TENANT_ISOLATION_VIOLATION", "message": ...}`
- **Missing/Expired Error:** `404 {"error_code": "RECORD_NOT_FOUND", "message": ...}`

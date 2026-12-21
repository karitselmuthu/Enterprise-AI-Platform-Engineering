# Recovery Results — Phase 10 (`10-security-governance`)

- **`test_recovery_after_policy_and_secrets_restoration` (`tests/recovery/test_security_recovery.py`):**
  1. Injected `policy_outage=true` and `secrets_outage=true` -> `/ready` returned `{"status": "degraded"}`.
  2. Cleared both flags (`false`) -> `/ready` returned `{"status": "ready"}`.
  3. Re-executed `POST /secrets/read` for `operator` on `/eaipe/phase10/service-token` -> returned `200`, `allowed=true`, masked value, and `kms_key_alias="alias/eaipe-phase10-cmk"`.

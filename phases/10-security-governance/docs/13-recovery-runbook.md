# Step 14 — Recovery Runbook

## 1. Policy Engine Outage (`503 POLICY_ENGINE_UNAVAILABLE`)

- **Symptom:** `/ready` returns `{"status": "degraded"}` and `/policies/evaluate` or `/guardrails/*` returns HTTP `503`.
- **Mitigation (Fail-Closed Guarantee):** Requests remain blocked rather than defaulting open.
- **Recovery:**
  1. Restore YAML configuration or clear outage toggle (`POST /admin/toggle-outage` with `{"policy_outage": false}`).
  2. Verify `GET /ready` returns `{"status": "ready"}`.
  3. Confirm allowed requests return `effect = "ALLOW"` and audit log captures restored evaluations.

## 2. Secrets Manager / KMS Backend Outage (`503 SECRETS_BACKEND_UNAVAILABLE`)

- **Symptom:** `/secrets/read` returns HTTP `503` even for `operator` / `admin` principals.
- **Recovery:**
  1. Confirm LocalStack (`iam,kms,secretsmanager,logs`) health endpoint or clear outage flag (`{"secrets_outage": false}`).
  2. Re-run `POST /secrets/read` for `/eaipe/phase10/service-token` and verify masked metadata + `kms_key_alias`.

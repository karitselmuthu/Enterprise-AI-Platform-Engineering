# Recovery Runbook — Phase 08

## 1. Recovering a Degraded / Throttled Model Tier
1. Inspect model availability & active fault states via `GET /models`.
2. Restore affected tier locally via `POST /providers/toggle` (`{"model_id": "reasoning-pro", "fault_mode": "ok"}`), or check AWS Bedrock service quotas / CloudWatch alarms in AWS Sandbox.
3. Verify `GET /ready` reports `available_models: "3"`.
4. Submit a test `reasoning` completion via `POST /inference/complete` and confirm `routed_model: "reasoning-pro"` and `fallback_used: false`.

## 2. Resetting Tenant Budget / Adjusting Spend Caps
Raise `INF_TENANT_BUDGET_USD` in environment config for approved tenant tiers and restart cleanly (`tests/security/test_budget_and_log_redaction.py`).

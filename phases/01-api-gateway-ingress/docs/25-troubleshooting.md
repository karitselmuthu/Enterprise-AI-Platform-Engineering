# 25 — Troubleshooting Guide

> **Phase:** `01-api-gateway-ingress`

| Symptom | Likely Cause | Resolution |
| :--- | :--- | :--- |
| `401 TOKEN_EXPIRED` | Caller JWT `exp` timestamp is in the past | Re-issue a fresh JWT from the issuer |
| `403 Cross-tenant request submission is forbidden` | Non-admin JWT `tenant_id` differs from payload `tenant_id` | Ensure token `tenant_id` matches request body `tenant_id` |
| `415 Content-Type header must be application/json` | Missing or non-JSON `Content-Type` header | Set `Content-Type: application/json` |
| `ConfigurationError` on startup | Short `GATEWAY_JWT_SECRET` (<16 chars) or non-positive timeout/rate limit | Fix `.env` or `config/gateway.yaml` values |
| `InsecureKeyLengthWarning` in logs | HMAC key shorter than 32 bytes | Use a ≥32-byte secret for `HS256` |

# Step 14 — Recovery Runbook (`13-finops`)

1. If usage writes fail (`503 FINOPS_BACKEND_UNAVAILABLE`), confirm `/ready` status (`degraded`).
2. Restore collector (`POST /finops/admin/toggle-outage` with `{"outage": false}`).
3. Re-submit missing/buffered usage entries and verify reconciled spend on `GET /finops/summary`.

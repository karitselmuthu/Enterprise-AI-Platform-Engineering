# Failure Analysis — Phase 08

| Injected Fault | Test Suite | Observed Result | Control |
| :--- | :--- | :--- | :--- |
| Throttled (`429`), timeout (`504`), unavailable (`503`), malformed (`502`) with fallback disabled | `test_provider_faults.py` | Returns exact typed HTTP status codes; all-down flips `/ready` to `503` | Explicit caller visibility via `allow_fallback=false` |
| All 4 faults with `allow_fallback=true` | `test_provider_fallback.py` | Transitions `reasoning-pro -> balanced-std` cleanly (`fallback_used=true`) | Declarative approved `fallback_chain` |
| Tenant USD budget cap hit | `test_budget_and_log_redaction.py` | Rejects cleanly with HTTP `402 BUDGET_EXHAUSTED` while isolating other tenants | Tenant-scoped spend ledger |
| Sensitive token in prompt | `test_budget_and_log_redaction.py` | Secret marker excluded from emitted structured logs | `redact_prompt_in_logs=true` |

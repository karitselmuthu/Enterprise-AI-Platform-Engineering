# Failure Scenarios — Phase 08

| Fault Mode | Provider HTTP Code | Error Code | Fallback Eligible |
| :--- | :---: | :--- | :---: |
| `throttled` | `429` | `PROVIDER_THROTTLED` | Yes |
| `timeout` | `504` | `PROVIDER_TIMEOUT` | Yes |
| `unavailable` | `503` | `PROVIDER_UNAVAILABLE` | Yes |
| `malformed` | `502` | `MALFORMED_MODEL_OUTPUT` | Yes |
| Tenant USD cap reached | `402` | `BUDGET_EXHAUSTED` | No (policy guardrail) |

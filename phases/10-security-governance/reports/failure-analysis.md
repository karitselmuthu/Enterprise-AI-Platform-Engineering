# Failure Analysis — Phase 10 (`10-security-governance`)

| Failure Injection / Negative Scenario | Observed Response | Fail-Closed Compliant? |
|---|---|---|
| `policy_outage=true` (`POST /policies/evaluate`) | HTTP `503 POLICY_ENGINE_UNAVAILABLE`, `/ready` -> `degraded` | Yes |
| `secrets_outage=true` (`POST /secrets/read`) | HTTP `503 SECRETS_BACKEND_UNAVAILABLE` | Yes |
| LocalStack `ClientError` (`DescribeKey`) | HTTP `503 SECRETS_BACKEND_UNAVAILABLE` | Yes |
| Disallowed tool (`analyst` -> `scale_service_replicas`) | `allowed=false`, `effect="DENY"`, `reason_code="TOOL_NOT_PERMITTED"` | Yes |
| Out-of-prefix secret (`/other-tenant/prod/root-key`) | HTTP `403 SECRET_ACCESS_DENIED` | Yes |
| Prompt injection (`ignore previous instructions`, etc.) | `safe=false`, `reason_code="PROMPT_INJECTION_DETECTED"` | Yes |

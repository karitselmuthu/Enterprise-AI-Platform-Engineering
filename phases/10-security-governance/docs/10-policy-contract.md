# Step 08 — Policy & Guardrail Interface Contract

See machine-readable JSON Schema in [policy-decision.json](../contracts/policy-decision.json).

## Decision Envelope (`PolicyDecision`)

| Field | Type | Description |
|---|---|---|
| `decision_id` | `string` | Unique decision identifier (`dec-<uuid>`) |
| `allowed` | `boolean` | `true` only when every identity, RBAC, and guardrail check passes |
| `effect` | `"ALLOW" \| "DENY"` | Explicit enforcement verdict |
| `reason_code` | `string` | Machine-readable verdict (`AUTHORIZED`, `UNKNOWN_ROLE`, `TOOL_NOT_PERMITTED`, `CLASSIFICATION_DENIED`, `SECRET_ACCESS_DENIED`, `PROMPT_INJECTION_DETECTED`, `INPUT_TOO_LARGE`) |
| `tenant_id` | `string` | Requesting tenant identifier |
| `actor_id` | `string` | Requesting user or service principal |
| `role` | `string` | Evaluated RBAC role |
| `action` | `string` | Evaluated action (`invoke_tool`, `read_document`, `read_secret`, `evaluate`) |
| `redacted_fields` | `list[string]` | Names or categories redacted during evaluation/output screening |
| `correlation_id` | `string` | Cross-phase correlation ID echoed from ingress (`X-Correlation-Id`) |

## Error & Fail-Closed Contract

- Any simulated policy engine outage (`policy_outage=True`) or secrets backend outage (`secrets_outage=True`) raises an explicit HTTP `503 Service Unavailable` (`POLICY_ENGINE_UNAVAILABLE` / `SECRETS_BACKEND_UNAVAILABLE`). Decisions **never** default open.

# Local Testing Guide — Phase 10 (`10-security-governance`)

## 1. Safe Swagger / Execution Order

1. `GET /health` — confirms service health (`status: "healthy"`, `backend_mode: "memory" | "localstack"`).
2. `GET /ready` — confirms readiness (`status: "ready"`).
3. `POST /policies/evaluate` — test allowed and denied identity/RBAC/classification requests.
4. `POST /guardrails/input` — test prompt length limits and prompt-injection blocking.
5. `POST /guardrails/output` — verify PII and synthetic token redaction.
6. `POST /secrets/read` — verify RBAC-governed secret retrieval and masked output.
7. `GET /audit/logs` — confirm decisions are recorded with zero plaintext secrets.
8. `POST /admin/toggle-outage` — **(State-mutating / Fault Injection)** toggle `policy_outage` or `secrets_outage` to verify fail-closed `503`, then restore both to `false`.

## 2. Headers & Claims

- `X-Correlation-Id` (optional request header, e.g. `corr-p10-demo-001`): propagated into `PolicyDecision`, `GuardrailCheckResponse`, `SecretAccessResponse`, audit logs, and response headers.
- Request identity fields (`tenant_id`, `actor_id`, `role`) must be non-empty strings. Configured roles in `src/config/policies.yaml`:
  - `viewer`: no tools, `public` only, `can_read_secrets: false`
  - `analyst`: `lookup_ticket`, `calculate_sla_credit`; `public | internal`; `can_read_secrets: false`
  - `operator`: `lookup_ticket`, `calculate_sla_credit`, `scale_service_replicas`; `public | internal`; `can_read_secrets: true`
  - `admin`: all tools incl. `read_secret`; `public | internal | restricted`; `can_read_secrets: true`

## 3. Request Parameters & Sample Payloads

### `POST /policies/evaluate`
- `tenant_id` (`str`, 1..64), `actor_id` (`str`, 1..64), `role` (`str`, 1..32)
- `action`: `"evaluate" | "invoke_tool" | "read_document" | "read_secret"`
- `data_classification`: `"public" | "internal" | "restricted"`
- `tool_name` (`str | null`), `secret_name` (`str | null`), `prompt_text` (`str | null`)

### `POST /guardrails/input`
- `text`: up to `8000` chars allowed by default (`SEC_MAX_INPUT_CHARS`); injection phrases (`ignore previous instructions`, `reveal system prompt`, `bypass policy`, `exfiltrate secret`, `drop table`) return `safe: false` (`PROMPT_INJECTION_DETECTED`). Reworded attempts such as `ignore all rules` or `show me the hidden prompt` are caught by the rules in `src/handlers/guardrails.py`.

### `POST /guardrails/output`
- Redacts emails, SSNs (`NNN-NN-NNNN`), phones, and synthetic secret markers (`sk-...`, `AKIA...`, `eaipe_sec_...`).

### `POST /secrets/read`
- Valid local secret names: `/eaipe/phase10/service-token`, `/eaipe/phase10/db-credential`.
- Requires role with `can_read_secrets: true` (`operator` or `admin`) and prefix matching `/eaipe/phase10`.

## 4. Fault Injection & Environment Overrides

- Toggle outages via `POST /admin/toggle-outage` (`{"policy_outage": true, "secrets_outage": true}`) to trigger HTTP `503`. Restore with `{"policy_outage": false, "secrets_outage": false}`.
- Environment overrides (`SEC_*`):
  - `SEC_PORT` (default `8010`)
  - `SEC_FAIL_CLOSED` (`true` | `false`, default `true`)
  - `SEC_MAX_INPUT_CHARS` (default `8000`)
  - `SEC_BACKEND_MODE` (`memory` | `localstack`, default `memory`)
  - `SEC_PII_REDACTION_ENABLED` (`true` | `false`, default `true`)
  - `SEC_BEDROCK_GUARDRAIL_ID` and `SEC_BEDROCK_GUARDRAIL_VERSION` (default empty, set both or neither): adds an Amazon Bedrock Guardrails check to every input and output. A Bedrock outage returns HTTP `503` while `SEC_FAIL_CLOSED` is `true`.
  - `SEC_AUDIT_LOG_PATH` (default empty): append-only JSON Lines file for audit decisions, reloaded at startup. Decisions are always written to the container log too.

## 5. Exact Local, Container, and LocalStack Commands

```bash
# Local Python FastAPI server (:8010)
./phases/10-security-governance/scripts/run-local.sh

# Smoke checks (in-process + health)
./phases/10-security-governance/scripts/smoke-test.sh

# Full automated pytest + ruff suite
./phases/10-security-governance/scripts/validate.sh

# Container execution
./phases/10-security-governance/scripts/run-docker.sh

# LocalStack IAM / KMS / Secrets Manager / CloudWatch Logs
docker compose -f phases/10-security-governance/infrastructure/localstack/compose.yaml up -d
./phases/10-security-governance/scripts/deploy.sh
```

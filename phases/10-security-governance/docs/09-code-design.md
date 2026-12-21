# Step 08 — Code Design & Development Sequence

## Module Responsibilities

1. **`src/config/settings.py`** (`SecuritySettings`, `PhaseSettings`, `SecurityConfigError`, `load_security_settings`): Loads `config/security-targets.yaml` and `src/config/policies.yaml` with `SEC_*` environment variable overrides and validates numeric/non-empty invariants.
2. **`src/application/models.py`**: Defines Pydantic request/response models (`PolicyEvaluateRequest`, `PolicyDecision`, `InputGuardrailRequest`, `OutputGuardrailRequest`, `GuardrailCheckResponse`, `SecretAccessRequest`, `SecretAccessResponse`, `ToggleSecurityRequest`) with `json_schema_extra={"example": ...}` for Swagger UI.
3. **`src/handlers/guardrails.py`**: Pure, stateless functions `inspect_input(...)` (size limit + injection patterns) and `sanitize_output(...)` (PII email/phone/SSN and credential token redaction).
4. **`src/handlers/secrets_adapter.py`**: `SecretsAndKmsAdapter` enforcing prefix boundaries (`/eaipe/phase10`), KMS key alias metadata, `memory` vs `localstack` boto3 mode, and explicit outage simulation.
5. **`src/application/policy_service.py`**: Coordinates identity verification, RBAC tool and classification decisions, secret access governance, fail-closed `503` outages, and sanitized `audit_log` entries.
6. **`src/application/router.py` & `src/application/main.py`**: Exposes FastAPI endpoints (`/health`, `/ready`, `/policies/evaluate`, `/guardrails/input`, `/guardrails/output`, `/secrets/read`, `/audit/logs`, `/admin/toggle-outage`) and builds `SecurityContainer` + `create_security_app`.

# 04 Functional Requirements — Phase 10

| ID | Requirement | Endpoint / Module | Acceptance Condition |
| :--- | :--- | :--- | :--- |
| `FR-001` | Validate caller identity, role & tenant claim | `POST /policy/evaluate` | Reject unknown/malformed identities (`401`/`403`) |
| `FR-002` | Enforce role-to-tool & classification policy | `PolicyService` + `policies.yaml` | Allow `lookup_ticket` for `analyst`; deny `scale_service_replicas` (`DENY`) unless `operator`/`admin` |
| `FR-003` | Inspect input prompts for injection & PII | `POST /guardrails/input` | Block prompt-injection signatures (`blocked=true`); redact emails/SSNs/tokens cleanly |
| `FR-004` | Inspect & sanitize model/tool outputs | `POST /guardrails/output` | Redact sensitive PII/secrets (`[REDACTED_PII]`, `[REDACTED_SECRET]`) before returning to caller |
| `FR-005` | Enforce tenant & role boundaries on secrets | `POST /secrets/access` | Enforce secret prefix & allowed roles; zero secret values leaked in audit logs |
| `FR-006` | Verify KMS encryption metadata readiness | `SecretsAndKmsAdapter` | Supports LocalStack KMS & Secrets Manager interfaces cleanly |
| `FR-007` | Fail closed on policy/secret outage & recover | `POST /security/toggle` | Outage returns `503` (never defaults to `ALLOW`); recovery restores checks |
| `FR-008` | Audit decisions without leaking credentials | `GET /audit`, `/health`, `/ready`, `/metrics` | 100% decisions recorded with sanitized metadata |

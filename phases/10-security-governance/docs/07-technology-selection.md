# Step 06 — Technology Selection & LocalStack Alignment

## LocalStack Service Assessment (`iam,kms,secretsmanager,logs`)

The Phase 10 README lists `iam`, `kms`, `secretsmanager`, and `logs` for LocalStack. Unlike Phase 07 (`opensearch`/`bedrock`) and Phase 08 (`bedrock`), **all four Phase 10 AWS services are supported in LocalStack Community 3.8**:

| Capability | Local Python Mode (Default) | LocalStack Community 3.8 Mode | AWS Sandbox Equivalent |
|---|---|---|---|
| Identity & RBAC Policy | In-memory YAML policy evaluator (`src/config/policies.yaml`) | IAM Roles / Inline Policies (`iam`) + local RBAC matrix | AWS IAM + Verified Permissions / Bedrock Guardrails |
| Encryption Key Management | Synthetic KMS CMK reference (`alias/eaipe-phase10-cmk`) & envelope metadata | `kms` (`CreateKey`, `CreateAlias`, `Encrypt`, `Decrypt`) | AWS KMS Customer Managed Key (annual rotation enabled) |
| Secret Retrieval | In-memory secret store (`/eaipe/phase10/*`) with zero-log redaction | `secretsmanager` (`CreateSecret`, `GetSecretValue`) | AWS Secrets Manager + KMS encryption |
| Guardrails & Redaction | Deterministic regex + signature rules (`src/handlers/guardrails.py`) | Local Python runtime guardrails | Amazon Bedrock Guardrails (Content Filters + PII Redaction) |
| Audit Logging | Structured JSON logging + sanitized in-memory ring buffer | CloudWatch Logs (`logs` group `/eaipe/phase10`) | CloudWatch Logs (365-day retention) + CloudTrail |

![Local vs AWS Architecture Selection](diagrams/security-architecture-selection.svg)

*Source: [security-architecture-selection.html](diagrams/security-architecture-selection.html)*

## Architectural Decisions

- [ADR-001: Policy Engine & Runtime Guardrails](adr/ADR-001-policy-and-guardrails.md)
- [ADR-002: Secrets Manager, KMS, and LocalStack Modes](adr/ADR-002-secrets-kms-localstack.md)

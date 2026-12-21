# ADR-002: Dual In-Memory & LocalStack Secrets Manager / KMS Adapter

- **Status:** Accepted
- **Phase:** `10-security-governance`

## Context

The Phase 10 LocalStack configuration supports `iam,kms,secretsmanager,logs` in LocalStack Community 3.8, while automated unit/CI test runs must execute quickly without requiring Docker or live AWS credentials.

## Decision

Create `SecretsAndKmsAdapter` (`src/handlers/secrets_adapter.py`) supporting `backend_mode="memory"` (default for local Python & CI pytest) and `backend_mode="localstack"` (boto3 `secretsmanager` + `kms` targeting `SEC_LOCALSTACK_ENDPOINT` when Docker/LocalStack is running). Keep both modes strictly fail-closed on outage and strip secret values from logs and audit trails.

## Consequences

- **Positive:** Fast offline unit/security/boundary tests plus real AWS SDK integration verification against LocalStack `iam,kms,secretsmanager,logs`.
- **Trade-off:** Local unit tests simulate KMS envelope metadata rather than hardware HSM cryptography.

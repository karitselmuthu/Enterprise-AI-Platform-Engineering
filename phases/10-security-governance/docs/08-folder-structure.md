# Step 07 — Folder Structure

```text
10-security-governance/
├── README.md
├── LOCAL_TESTING.md
├── .env.example
├── Dockerfile
├── docker-compose.yaml
├── config/
│   └── security-targets.yaml
├── contracts/
│   └── policy-decision.json
├── src/
│   ├── application/
│   │   ├── main.py              # FastAPI app factory, container, /health /ready
│   │   ├── models.py            # Pydantic request/response schemas with Swagger examples
│   │   ├── policy_service.py    # Identity, RBAC, fail-closed checks, audit log
│   │   └── router.py            # Security & guardrail API routes
│   ├── handlers/
│   │   ├── guardrails.py        # Input injection screening & output PII/secret redaction
│   │   └── secrets_adapter.py   # Memory / LocalStack Secrets Manager + KMS boundary
│   └── config/
│       ├── policies.yaml        # Roles, tool allowlists, classifications, guardrail signatures
│       └── settings.py          # SecuritySettings & YAML/env loader
├── infrastructure/
│   ├── terraform/               # IAM, KMS CMK, Secrets Manager, CloudWatch Logs
│   └── localstack/compose.yaml  # SERVICES=iam,kms,secretsmanager,logs
├── fixtures/
│   ├── valid/
│   ├── invalid/
│   ├── synthetic/
│   ├── identities/
│   ├── policies/
│   └── prompts/
├── tests/                       # 9 categories: unit, integration, negative, edge_cases, failure_injection, failover, recovery, performance, security
├── scripts/
└── reports/
```

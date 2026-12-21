# Step 11 — Test Scenarios & Fixtures Catalogue

## Fixture Directories

- `fixtures/identities/sample-identities.json`: Synthetic principals (`viewer`, `analyst`, `operator`, `admin`)
- `fixtures/policies/rbac-matrix.json`: Role -> permitted tool, classification, and secret flags
- `fixtures/prompts/sample-prompts.json`: Safe queries vs. injection overrides and policy bypass prompts
- `fixtures/valid/policy-requests.json`: Permitted tool and document evaluation inputs
- `fixtures/invalid/denied-requests.json`: Denied tool calls, restricted classifications, unknown roles
- `fixtures/synthetic/guardrail-cases.json`: Synthetic email, SSN, phone, and secret path fixtures

## 9-Category Suite Coverage

| Category | Test File | What It Verifies |
|---|---|---|
| `unit` | `test_smoke.py`, `test_policy_and_guardrails.py` | Settings overrides, fail-fast YAML checks, `inspect_input`, `sanitize_output` |
| `integration` | `test_security_api.py` | Health/readiness, policy allow/deny, masked secret retrieval, sanitized audit logs |
| `negative` | `test_invalid_security_requests.py` | Blank identity denial (`MISSING_IDENTITY`), `404 SECRET_NOT_FOUND`, `422` validation |
| `edge_cases` | `test_guardrail_boundaries.py` | Exact `max_input_chars` boundary, `max_input_chars + 1`, PII toggle vs secret tokens |
| `failure_injection` | `test_fail_closed_outages.py` | Fail-closed HTTP `503` on policy or secrets outage |
| `failover` | `test_localstack_failover.py` | LocalStack `ClientError` fails closed cleanly with `503 SECRETS_BACKEND_UNAVAILABLE` |
| `recovery` | `test_security_recovery.py` | Restoration of `/ready` and secret retrieval after clearing outages |
| `performance` | `test_guardrail_latency.py` | 40 sequential evaluations measuring P95 latency < 20 ms |
| `security` | `test_rbac_and_injections.py` | RBAC matrix enforcement, secret prefix isolation, injection matrix blocking |

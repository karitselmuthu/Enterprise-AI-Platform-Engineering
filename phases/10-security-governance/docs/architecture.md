# Architecture — Phase 10: Security, AI Governance and Runtime Guardrails

See [06-architecture.md](06-architecture.md) for the full Step 05 component architecture, request enforcement sequence, trust boundaries, and fail-closed guarantees.

## Diagrams

- [Security and Guardrails Flow](diagrams/security-flow.svg) ([security-flow.html](diagrams/security-flow.html))
- [Local vs AWS Architecture Selection](diagrams/security-architecture-selection.svg) ([security-architecture-selection.html](diagrams/security-architecture-selection.html))

## Trust Boundaries

| Boundary | Upstream | Downstream | Control |
|---|---|---|---|
| Ingress / Caller Context | External / Agent Caller | `PolicyService` | Validated `tenant_id`, `actor_id`, `role` |
| Untrusted Prompt Boundary | User / RAG / Agent input | `inspect_input` | Length cap + prompt-injection pattern denylist |
| Tool & Data Authorization | Agent runtime | `evaluate_policy` | Role tool allowlist + classification matrix |
| Secret & Key Boundary | Policy-approved caller | `SecretsAndKmsAdapter` | Scoped prefix + `can_read_secrets` + KMS CMK |
| Model Egress Boundary | LLM / Tool output | `sanitize_output` | PII and credential marker redaction |

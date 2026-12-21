# ADR-001: Deterministic YAML RBAC Policy Engine and Regex/Signature Guardrails

- **Status:** Accepted
- **Phase:** `10-security-governance`

## Context

Agent and RAG workloads require fast (< 20 ms P95), reproducible authorization and prompt/output safety checks locally on an 8 GB Mac without downloading heavyweight ML classifier models or calling paid external APIs.

## Decision

Implement a deterministic, fail-closed policy evaluator backed by `src/config/policies.yaml` plus a stateless guardrail handler (`src/handlers/guardrails.py`) for prompt injection detection and PII/credential redaction.

## Consequences

- **Positive:** Zero heavy runtime dependencies, deterministic testability across all 9 test categories, sub-5 ms evaluation latency, and strict fail-closed semantics on backend outages.
- **Trade-off:** Pattern-based guardrails do not catch novel semantic paraphrasing without external classifier integration (noted for production Bedrock Guardrails pairing).

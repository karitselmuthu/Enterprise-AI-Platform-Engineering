# Phase 10 — Architecture and Security Enforcement Flow

## Overview

Phase 10 provides an independent **Security, AI Governance and Runtime Guardrails** control plane (`10-security-governance`, port `8010`). It sits across the AI execution boundary to authenticate caller identity context, enforce least-privilege RBAC for tool calls and document classifications, inspect untrusted prompts for injection/jailbreak patterns, redact PII and synthetic secret markers from model outputs, broker scoped secret retrieval via KMS-backed envelope protection, and fail closed (`503`) whenever policy or secrets backends are unavailable.

## Visual Architecture & Flow

![Security and Guardrails Flow](diagrams/security-flow.svg)

*Source: [security-flow.html](diagrams/security-flow.html)*

## Enforcement Sequence

1. **Identity & Context Validation (`authentication / identity`)** — Extracts and validates `tenant_id`, `actor_id`, `role`, and `correlation_id`. Missing or unknown roles are denied with `403` / `effect = "DENY"` (`UNKNOWN_ROLE` / `MISSING_IDENTITY`).
2. **Input Guardrail Inspection (`guardrails.inspect_input`)** — Checks character bounds (`max_input_chars: 8000`) and scans against configurable injection signatures (`ignore previous instructions`, `reveal system prompt`, `bypass policy`, `exfiltrate secret`, `drop table`). Blocked prompts short-circuit with `effect = "DENY"` and `PROMPT_INJECTION_DETECTED` or `INPUT_TOO_LARGE`.
3. **RBAC Policy Decision (`PolicyService.evaluate_policy`)** — Evaluates requested `action` / `tool_name` and `data_classification` against `src/config/policies.yaml`. Denies unpermitted tools (`TOOL_NOT_PERMITTED`) or classifications (`CLASSIFICATION_DENIED`).
4. **Scoped Secret & KMS Boundary (`SecretsAndKmsAdapter`)** — Authorizes secret prefix access (`/eaipe/phase10/*`) only when `can_read_secrets: true`, tracks KMS key alias (`alias/eaipe-phase10-cmk`) usage, and never writes secret plaintext to logs.
5. **Output Guardrail Sanitization (`guardrails.sanitize_output`)** — Redacts email addresses, phone numbers, SSNs, and synthetic credential markers (`sk-...`, `AKIA...`) before returning text downstream.
6. **Fail-Closed Outage Guard** — If policy engine outage or secret/KMS backend outage is active, evaluation rejects requests with HTTP `503` (`POLICY_ENGINE_UNAVAILABLE` / `SECRETS_BACKEND_UNAVAILABLE`) rather than defaulting open.
7. **Sanitized Audit Trail** — Appends correlation-linked security decisions (`decision_id`, `effect`, `reason_code`, `redacted_fields`) with zero secret plaintext.

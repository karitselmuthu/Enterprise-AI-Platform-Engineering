# 02 Scope — Phase 10 Security, AI Governance and Runtime Guardrails

## In Scope
- Synthetic identity & role-based tool permission evaluation (`viewer`, `analyst`, `operator`, `admin` roles across `lookup_ticket`, `calculate_sla_credit`, `scale_service_replicas`, `read_secret`).
- Runtime AI input guardrails (prompt-injection pattern detection, max payload limits, PII redaction) and output safety filtering/redaction.
- Secret access boundary enforcement (tenant + role prefix scoped Secrets Manager + KMS metadata checks; secret values never returned in audit telemetry).
- Fail-closed policy & secret dependency outage modes (`503 POLICY_ENGINE_UNAVAILABLE` / `503 SECRET_STORE_UNAVAILABLE`).
- Runtime CWPP alignment telemetry notes (GuardDuty Runtime Monitoring + AWS Inspector posture).

## Out of Scope
- Edge JWT signature issuance/rate-limiting (already in Phase 01 ingress).
- Cross-phase telemetry trace dashboards & evaluation pipelines (Phase 11 `11-observability-agentops`).
- Billing/budget chargeback tracking (Phase 13 `13-finops`).

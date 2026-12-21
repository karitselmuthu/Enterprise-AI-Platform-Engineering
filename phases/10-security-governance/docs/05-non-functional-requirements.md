# 05 Non-Functional Requirements — Phase 10

| ID | Category | Target | Measurement Method |
| :--- | :--- | :--- | :--- |
| `NFR-001` | Access Control | `0%` unauthorized high-risk tool executions allowed | Security & B-09 boundary tests |
| `NFR-002` | Guardrail Safety | `100%` of fixture prompt injections blocked; `100%` PII redacted | Integration & security suites |
| `NFR-003` | Secret Hygiene | Zero plaintext secrets/tokens emitted in audit events or logs | `caplog` + `/audit` inspection |
| `NFR-004` | Policy Latency | P95 evaluation & guardrail inspection `< 20 ms` locally | `tests/performance/` |
| `NFR-005` | Fail-Closed Reliability | PDP outage rejects requests cleanly (`503`) rather than failing open | Failure-injection tests |

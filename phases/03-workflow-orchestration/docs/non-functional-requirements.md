# Non-Functional Requirements — Phase 03 (Workflow Orchestration)

| Requirement ID | Category | Target | Measurement Method |
| :--- | :--- | :--- | :--- |
| NFR-001 | Execution Latency | P95 local 5-step workflow latency <= 150 ms (excluding simulated delays) | Automated performance test across 50 sequential executions |
| NFR-002 | Bounded Retries | Default `max_retries = 2`, backoff >= 10 ms locally (`2.0` backoff factor in ASL) | Unit and failure-injection tests |
| NFR-003 | Timeout Bound | Default `step_timeout_seconds = 1.5` | Failure-injection timeout test |
| NFR-004 | State Visibility | 100% of transitions recorded with ISO timestamps and step names | History inspection assertions |
| NFR-005 | Idempotency | 0 duplicate step executions for repeated `idempotency_key` submissions | Edge-case idempotency test |
| NFR-006 | Memory Cap | Container runs safely within `256m` memory / `0.5` CPU on an 8 GB Mac | `docker-compose.yaml` + RSS/container bounds |
| NFR-007 | Security & Privacy | Non-root container user, no hardcoded secrets, sensitive payload keys redacted in logs | DevSecOps scan + security test |
| NFR-008 | Fail-Fast Config | Invalid YAML or non-positive limits rejected at startup via `WorkflowConfigError` | Negative configuration tests |

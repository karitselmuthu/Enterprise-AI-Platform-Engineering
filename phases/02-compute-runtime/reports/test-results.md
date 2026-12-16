# Test Results — 02-compute-runtime

> **Question answered:** What evidence proves the implementation works?

- **Command:** `./phases/02-compute-runtime/scripts/validate.sh`
- **Static Lint (`ruff check`):** Passed (`All checks passed!`)
- **Automated Suite (`pytest`):** **16 passed** in `0.71s` (0 failed, 0 skipped)
- **Statement Coverage (`phases/02-compute-runtime/src`):** **95%** (`388` statements, `19` missed)
- **Artifacts:** `reports/junit.xml`, `reports/coverage.xml`

| Suite | Outcome | Scope |
| :--- | :--- | :--- |
| `tests/unit/` | Passed (5/5) | Lifecycle transitions, config defaults/overrides, JSON telemetry & RSS, smoke test |
| `tests/integration/` | Passed (2/2) | Startup timing (`9.50 ms`), probes (`/health`, `/ready`), 4 valid tasks, unready gate |
| `tests/negative/` | Passed (2/2) | 6 invalid config fixtures (`RuntimeConfigError`) + invalid task schema (`422`) |
| `tests/edge-case/` | Passed (2/2) | Concurrency semaphore cap (`503`) + memory limit guard (`503`) |
| `tests/failure-injection/` | Passed (2/2) | Injected liveness fault (`503`) + task timeout (`504`) |
| `tests/recovery/` | Passed (2/2) | In-flight task drain during shutdown + live subprocess `SIGTERM` exit `0` |
| `tests/failover/` | Passed (1/1) | Standby ECS task replacement when primary becomes unhealthy |

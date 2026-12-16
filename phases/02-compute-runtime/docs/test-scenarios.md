# Test Scenarios — Compute and Runtime

> **Phase:** `02-compute-runtime`

| Fixture File | Contents | Purpose |
| :--- | :--- | :--- |
| `fixtures/valid/tasks.jsonl` | 4 canonical service-request tasks across all categories | Verify happy-path task execution & telemetry |
| `fixtures/invalid/configs.json` | 6 invalid configuration overrides | Verify fail-fast `RuntimeConfigError` on startup |
| `fixtures/synthetic/scenarios.json` | 7 failure-injection & lifecycle scenarios (`RT-FI-01`..`07`) | Drive failure-injection and recovery test suites |

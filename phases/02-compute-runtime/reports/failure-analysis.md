# Failure Analysis — 02-compute-runtime

## Scenario Log

| ID | Injected Fault | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :--- |
| `RT-FI-01` | 6 invalid startup configs | Abort with `RuntimeConfigError` | All 6 raised `RuntimeConfigError` | Passed |
| `RT-FI-02` | Uninitialized (`starting`) state | `/health=200`, `/ready=503`, tasks `503` | Exact status codes observed | Passed |
| `RT-FI-03` | Liveness fault (`unhealthy`) | `/health=503`, `/ready=503`, tasks `503` | Exact status codes observed | Passed |
| `RT-FI-04` | 6 concurrent tasks vs limit 2 | Excess rejected (`503`), `in_flight` returns `0` | >=2 `200`, >=1 `503`, `in_flight == 0` | Passed |
| `RT-FI-05` | RSS > `256 MB` cap | `503 MEMORY_LIMIT_EXCEEDED` | `503` returned cleanly | Passed |
| `RT-FI-06` | Task duration > timeout (`0.02s`) | `504 TASK_TIMEOUT`, slot freed | `504` returned, `in_flight == 0` | Passed |
| `RT-FI-07` | `SIGTERM` during active task | `/ready=503`, active task completes, exit `0` | In-flight completed `200`; subprocess exited `0` | Passed |

# Recovery Results — 02-compute-runtime

- **Suite:** `tests/recovery/test_graceful_shutdown.py` (`2/2 passed`)
- **Observed Results:**
  1. `test_drain_waits_for_in_flight_task_and_blocks_new_tasks`: In-flight 150 ms task returned `200` during `initiate_shutdown("SIGTERM")`, while subsequent `/ready` and `/tasks/execute` calls returned `503` and `graceful_shutdown_completed == True`.
  2. `test_live_subprocess_sigterm_exits_cleanly`: Live Python subprocess registered `SIGTERM`, printed `READY`, received `signal.SIGTERM`, drained cleanly, printed `STOPPED 1`, and exited with return code `0`.

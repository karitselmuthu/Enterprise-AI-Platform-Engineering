# Failover Results — 02-compute-runtime

- **Suite:** `tests/failover/test_task_replacement.py` (`1/1 passed`)
- **Observed Result:** When primary instance `ecs-task-01` entered `unhealthy` state (`/ready -> 503`), standby replacement instance `ecs-task-02` passed `/ready` (`200`) and executed the incoming task (`200`, `instance_id == "ecs-task-02"`).

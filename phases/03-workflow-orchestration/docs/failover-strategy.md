# Failover Strategy — Phase 03 (Workflow Orchestration)

## Dependency Failure Handling
1. **Transient Task Failure:** Automated exponential retry inside `ProcessTask` up to `max_retries` (`2`).
2. **Primary Task Processor Unavailable:** When `WORKFLOW_FAILOVER_ENABLED=true` and primary is unavailable (`simulate_primary_unavailable=true` or health flag false), `TaskHandlerRegistry` routes `ProcessTask` to `standby-worker` and marks `failover_used=true`.
3. **Failover Disabled (`WORKFLOW_FAILOVER_ENABLED=false`):** Primary unavailability raises `TransientTaskError` and routes to `FAILED` once retries exhaust rather than routing unpredictably.
4. **Execution Store Unavailable:** `/ready` immediately returns `503` so upstream load balancers halt traffic before work starts.

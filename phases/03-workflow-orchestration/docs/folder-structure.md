# Folder Structure — Phase 03 (Workflow Orchestration)

| Path | Responsibility |
| :--- | :--- |
| `workflows/service-request.asl.json` | Canonical Amazon States Language definition for the 5-step workflow |
| `config/workflow-targets.yaml` | Default orchestrator limits, retries, timeout, and target latencies |
| `src/config/settings.py` | Fail-fast YAML + `WORKFLOW_*` environment loader (`WorkflowSettings`) |
| `src/application/models.py` | Typed Pydantic contracts with Swagger `json_schema_extra` examples |
| `src/handlers/state_store.py` | Thread-safe execution state, checkpoints, idempotency index, and history |
| `src/handlers/task_handlers.py` | Simulated step handlers (`receive`, `validate`, `process`, `verify`, `complete`) + standby processor |
| `src/handlers/orchestrator.py` | State machine runner (retries, backoff, timeout, pause/resume, failover) |
| `src/handlers/stepfunctions_adapter.py` | `boto3` Step Functions `start_execution` / `describe_execution` adapter |
| `src/application/router.py` & `main.py` | FastAPI probes and execution control endpoints on port `8003` |
| `infrastructure/terraform/` & `localstack/` | Scoped AWS Step Functions + CloudWatch Logs + IAM IaC & compose stack |
| `fixtures/` & `tests/` | Synthetic scenarios and 9 validation suites covering unit through security |

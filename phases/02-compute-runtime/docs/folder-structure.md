# Folder Structure — Phase 02 (Compute and Runtime)

> **Phase:** `02-compute-runtime`

| Directory / File | Responsibility |
| :--- | :--- |
| `config/runtime-targets.yaml` | Tunable runtime caps (concurrency, timeout, drain grace, memory/CPU limits, performance targets) |
| `src/config/settings.py` | Fail-fast YAML + `RUNTIME_*` environment loader |
| `src/application/{models,lifecycle,router,main}.py` | Task schemas, lifecycle state machine, HTTP probe & task endpoints, FastAPI lifespan + signal registration |
| `src/handlers/{task_runner,shutdown,telemetry}.py` | Bounded task execution, `SIGTERM` draining controller, structured JSON telemetry |
| `Dockerfile` & `docker-compose.yaml` | Slim container build and `256m` / `0.5 vCPU` constrained runtime |
| `infrastructure/terraform/` | AWS ECR repository, ECS cluster, Fargate task definition, and CloudWatch Log Group |
| `infrastructure/localstack/` | Scoped LocalStack (`ecs,ecr,logs`) compose definition |
| `fixtures/` | Valid tasks, invalid configs, boundary inputs, and failure/recovery manifests |
| `tests/{unit,integration,negative,edge-case,failure-injection,recovery,failover}/` | Automated verification aligned to requirements and failure scenarios |
| `scripts/` | `setup.sh`, `deploy.sh`, `run-local.sh`, `run-docker.sh`, `smoke-test.sh`, `validate.sh`, `destroy.sh` |
| `reports/` | Execution, test, failure-analysis, recovery, failover, and phase-assessment evidence |

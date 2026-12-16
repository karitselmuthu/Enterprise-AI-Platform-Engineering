# Execution Results — 02-compute-runtime

| Stage | Environment | Status | Observed Evidence |
| :--- | :--- | :--- | :--- |
| Local Python | `uv` + `uvicorn` / `TestClient` | **Passed** | `smoke-test.sh` passed; startup `9.50 ms`, P95 task latency `0.708 ms`, RSS `51.75 MB` |
| OS Signal Test | Python Subprocess (`SIGTERM`) | **Passed** | `test_live_subprocess_sigterm_exits_cleanly` printed `STOPPED 1` and exited `0` |
| Docker / Colima | `Dockerfile` + `docker-compose.yaml` | Configured (Pending live run) | Slim image + `256m` mem cap + `HEALTHCHECK` authored |
| LocalStack / AWS | `infrastructure/terraform/` (`ecs,ecr,logs`) | Configured (`terraform fmt` OK) | ECR, ECS cluster, Fargate task def, CloudWatch Log Group ready; live apply deferred |

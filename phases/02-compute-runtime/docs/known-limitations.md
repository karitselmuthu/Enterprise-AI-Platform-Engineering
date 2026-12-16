# Known Limitations — Compute and Runtime

> **Phase:** `02-compute-runtime`

1. **Single-container / local process validation only:** Live Docker/Colima build, LocalStack ECS/ECR apply, and AWS ECS Fargate sandbox deployment were configured and syntax-checked (`terraform fmt -check`), with live container/AWS execution deferred to an interactive session.
2. **CPU-only synchronous `task_runner`:** Tasks run in FastAPI threadpool workers (`def execute_task`); async streaming and multi-step orchestration are deferred to Phase 03+.
3. **Simulated memory cap test:** `test_memory_limit_guard_blocks_before_oom` uses `simulated_memory_override_mb` rather than allocating 256 MB of real RAM on the 8 GB host.

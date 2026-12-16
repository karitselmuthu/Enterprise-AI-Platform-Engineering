# Technology Selection — Phase 03 (Workflow Orchestration)

| Capability | Local Implementation | AWS & LocalStack Equivalent | Rationale |
| :--- | :--- | :--- | :--- |
| State machine spec | Amazon States Language (`workflows/service-request.asl.json`) | AWS Step Functions State Machine | Shared declarative contract across local engine, LocalStack, and AWS |
| Orchestration engine | Python deterministic state machine (`orchestrator.py`) | AWS Step Functions Standard Workflow | Fast sub-millisecond local testing, full pause/interrupt introspection on an 8 GB Mac |
| Task steps | Simulated Python step handlers (`task_handlers.py`) | AWS Lambda functions | Fault-injectable locally without spawning heavy containers per task |
| Checkpoint & history | Thread-safe in-memory `ExecutionStore` | Step Functions execution history | Zero external DB overhead locally while preserving full event sequence |
| HTTP Control Plane | FastAPI + Pydantic v2 on port `8003` | Step Functions Data/Control API (`boto3`) | Swagger UI testing, health probes, and clean local failure simulation |
| IaC & simulation | Terraform + LocalStack (`stepfunctions,lambda,logs`) | AWS Step Functions + Lambda + CloudWatch Logs | Validates AWS resource contracts cleanly inside `1024m` memory cap |

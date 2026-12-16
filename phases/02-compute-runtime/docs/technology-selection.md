# Technology Selection — Compute and Runtime

> **Phase:** `02-compute-runtime`

## Primary Runtime Choice vs. Evaluated Alternatives

| Option | Fit for Phase 02 Goals | Trade-Offs | Decision |
| :--- | :--- | :--- | :--- |
| **Containerized Python Service (ECS with Fargate)** | Exercises full process/container lifecycle, `/health` + `/ready` probes, `SIGTERM` graceful draining, CPU/memory limits (`256m`), and task replacement. | Requires `Dockerfile`, container healthcheck, and explicit shutdown handling. | **Primary Implementation Target** |
| **AWS Lambda** | Great for stateless event-driven execution (`Phase 01` proxy), minimal idle cost. | Hides OS process lifecycle, `/ready` probes, and long-lived connection/task draining behind managed AWS invocations. | **Evaluated Alternative** |
| **Amazon EC2 / Auto Scaling Group** | Full OS control. | Too heavy for an 8 GB Mac learning loop and adds OS patching/AMI overhead deferred to specialized compute work. | **Rejected for Phase 02** |

## LocalStack Services Confirmed

The phase scaffold listed `lambda,ecs,ecr,logs`. Because **ECS with Fargate** is our primary target (and Lambda is evaluated only), Phase 02 scopes LocalStack to:

- `SERVICES=ecs,ecr,logs` (keeping host RAM overhead minimal on the 8 GB Mac).

# Business Problem Statement — Compute and Runtime

> **Phase:** `02-compute-runtime`  
> **Guiding Principle:** Build independently deployable, scalable and recoverable workloads.

## 1. Why the Sample Workload Needs a Reliable Runtime

In Phase 01, the API Gateway validated and dispatched enterprise service requests (`knowledge-query`, `incident-triage`, `access-request`, `deployment-approval`) into a synchronous in-process `MockBackend`. In production, those workloads cannot live inside the ingress proxy—they need an **independently deployable, scalable, and recoverable compute runtime**.

Without a disciplined compute runtime layer, the Enterprise Service Request Application (`reference-app`) suffers from four operational failures:

1. **Unsafe Startup & Silent Misconfiguration:** Processes boot with missing environment variables or invalid resource bounds and crash only after accepting live traffic.
2. **Blind Liveness & Readiness:** Load balancers and orchestrators cannot distinguish a starting/draining worker from a healthy worker, routing requests into dead or shutting-down processes.
3. **Abrupt Shutdown & Dropped In-Flight Work:** On `SIGTERM`/`SIGINT` during deployments or scale-in, workers terminate immediately without stopping new traffic (`503` readiness) or draining active tasks.
4. **Unbounded Resource Consumption:** Runaway tasks or large concurrency bursts exhaust memory/CPU on constrained hosts (8 GB Mac locally, Fargate tasks in AWS) without backpressure or concurrency caps.

## 2. What the Workload Does & Who Uses It

- **Workload Function:** Executes enterprise service-request tasks received from upstream ingress (`POST /tasks/execute` / worker processor wrapping `reference_app.handle_service_request`), tracks active in-flight work, enforces bounded concurrency and memory/CPU health, exposes `/health` and `/ready` lifecycle probes, and drains cleanly on shutdown.
- **Consumers & Stakeholders:**
  - **Upstream Ingress (Phase 01 API Gateway):** Relies on `/ready` and deterministic HTTP task execution (`200`/`503`/`429`).
  - **Container Orchestrator (Docker/Colima locally, Amazon ECS Fargate in AWS):** Relies on `/health`, `/ready`, exit codes, and `SIGTERM` graceful shutdown.
  - **Platform Engineers & SREs:** Rely on predictable startup, bounded resource usage (`<= 256 MB`), structured lifecycle logs, and fast task replacement recovery.

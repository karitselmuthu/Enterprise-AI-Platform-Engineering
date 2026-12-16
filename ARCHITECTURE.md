# System Architecture Overview

## Layered Design Philosophy

The Enterprise AI Platform is decomposed into 15 vertical and cross-cutting architectural layers. Each layer lives in `phases/<XX>-<layer-name>/` with identical internal structure so it can be developed, tested, fault-injected, and destroyed independently.

```text
[Client / Reference App]
        │
        ▼
[01 API Gateway & Ingress] ──► [10 Security & Governance]
        │
        ▼
[02 Compute Runtime] ◄──► [03 Workflow Orchestration] ◄──► [05 Messaging & Events]
        │                          │
        ▼                          ▼
[09 Agent Runtime & Tools]   [04 State Management] & [06 Memory & Caching]
        │
        ├──► [07 Enterprise RAG]
        └──► [08 Model Inference Routing]
        │
        ▼
[11 Observability & AgentOps] · [12 Reliability & DR] · [13 FinOps]
        │
        ▼
[14 Platform Integration] · [15 AI SDLC Integration]
```

## Folder Responsibilities

| Folder | Responsibility |
| :--- | :--- |
| `phases/` | Independent architecture layer implementations |
| `reference-app/` | Simple enterprise service request application used to exercise platform layers |
| `shared/` | Reusable utilities, contracts, schemas, and common Python libraries |
| `datasets/` | Common synthetic datasets for RAG, routing, evals, and load testing |
| `scripts/` | Project-wide automation (environment checks, scaffolding, validation) |
| `docs/` | Overall architecture and engineering standards |
| `reports/` | Consolidated validation and maturity reports across phases |
| `.github/workflows/` | Automated testing and deployment pipelines |

## Environment Progression

1. **Local Python**: Fast iteration on domain logic, contracts, handlers, and unit tests.
2. **Docker / Colima**: Containerized runtime validation with strict memory limits for 8 GB RAM hosts.
3. **LocalStack**: Local AWS API emulation (`SERVICES` scoped per phase to conserve memory).
4. **AWS Sandbox**: Production-equivalent verification for IAM boundaries, real throttling/failover, and cost telemetry.

## Mandatory Documentation Standard

Every phase maintains 10 core documents (8 in `docs/`, 2+ in `reports/`) answering specific engineering questions—see [docs/engineering-standards.md](docs/engineering-standards.md).

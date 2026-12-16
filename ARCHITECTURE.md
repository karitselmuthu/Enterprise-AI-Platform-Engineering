# System Architecture Overview

## Layered Design Philosophy

The Enterprise AI Platform is decomposed into **13 active architectural layers** (`01–13`) for independent construction, practical learning, and resilience validation, followed by **4 deferred integration and readiness phases** (`14–17`). Each layer lives in `phases/<XX>-<layer-name>/` with identical internal structure so it can be built, tested, broken, recovered, and destroyed independently.

![13-Layer Platform Architecture and Deferred Integration Scope](docs/diagrams/platform-architecture-layers.svg)

*Interactive source: [docs/diagrams/platform-architecture-layers.html](docs/diagrams/platform-architecture-layers.html)*

## Folder Responsibilities

| Folder | Responsibility |
| :--- | :--- |
| `phases/` | Independent architecture layer implementations (`01–13` active, `14–17` deferred) |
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

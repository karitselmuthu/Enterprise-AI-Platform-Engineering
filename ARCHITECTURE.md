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

## Agent Capabilities Mapped to Platform Layers

The existing 13-phase structure directly hosts all core agentic and enterprise platform capabilities without introducing a duplicate application layout. In particular, **Phase `03` implements the deterministic workflow graph**, **Phase `09` implements the bounded iterative agent reasoning loop**, and **Phase `04` supplies durable state and contextual memory** (see [ADR-001](phases/09-agent-runtime-tools/docs/adr/ADR-001-agent-runtime.md)).

| Agent / Platform Capability | Owning Phase(s) | Key Modules & Config | Responsibility |
| :--- | :---: | :--- | :--- |
| Workflow Graph, State & Memory | `03`–`04` | `orchestrator.py`, `stepfunctions_adapter.py`, `state_service.py`, `memory_service.py` | Deterministic checkpointed workflow state machine (`03`) paired with durable state, versioning & session memory (`04`) |
| Knowledge Retrieval (RAG) | `07` | `ingestion_service.py`, `retrieval_service.py`, `parser.py`, `chunker.py`, `embedder.py`, `vector_store.py` | Document parsing, chunking, ACL-filtered deterministic retrieval, citations & abstention; OpenSearch/Bedrock limits noted in assessment |
| Model Selection & Routing | `08` | `model_router.py`, `inference_service.py`, `config/routing-policy.yaml`, `ssm_policy_adapter.py` | Provider-neutral inference, policy-driven fallback, usage accounting & tenant model-budget enforcement |
| Agent Runtime, Tools & Approvals | `09` | `agent_runtime.py`, `tool_registry.py`, `planner.py`, `session_store.py`, `synthetic_tools.py` | Loop-bounded inner reasoning, typed tool schema enforcement, synthetic tool execution & consequential approval pause/resume |
| Identity, Policies & Guardrails | `01`, `10` | Auth/JWT handlers (`01`), `policy_service.py`, `policies.yaml`, `guardrails.py`, `secrets_adapter.py` (`10`) | Ingress auth (`01`), centralized RBAC tool/classification checks, prompt screening, PII/key redaction, IAM/KMS & secrets (`10`) |
| Tracing, Eval & Prompt Versioning | `11` (`08` config) | `telemetry.py`, `evaluator.py`, `redactor.py` (`11`) | Correlated span/log capture with redaction, prompt version registration, model ID tracking & regression gates |
| Reliability, Failover & DR | `12` | `health_service.py`, `recovery_controller.py`, `scripts/recovery/` | Threshold-gated regional failover, SHA-256 verified backups & RTO/RPO primary failback |
| Cost Attribution & Budgets | `08`, `13` | `cost_service.py`, `budget_evaluator.py`, TF `aws_budgets_budget` & warning alarm (`13`) | Mandatory allocation tagging, unit cost attribution, budget thresholds (`80%`/`100%`) & model downgrade hints |

## Environment & Validation Boundaries

1. **Local Python**: Fast iteration on domain logic, contracts, handlers, and unit tests.
2. **Docker / Colima**: Containerized runtime validation with strict memory limits for 8 GB RAM hosts.
3. **LocalStack**: Local AWS API emulation (`SERVICES` scoped per phase to conserve memory).
4. **AWS Sandbox**: Production-equivalent verification for IAM boundaries, real managed-service throttling/failover, and cost telemetry.

> **Local vs. AWS Validation:** Phase assessments (`phases/01`–`13`) record **local validation** results using deterministic doubles and scoped LocalStack containers. Real managed-service AWS Sandbox checks and consolidated end-to-end validation assemble in **Phase 14 (`14-platform-integration`)** alongside existing `tests/boundary/` suites without rewriting standalone layer implementations.

## Mandatory Documentation Standard

Every phase maintains 10 core documents (8 in `docs/`, 2+ in `reports/`) answering specific engineering questions—see [docs/engineering-standards.md](docs/engineering-standards.md). Where both general baseline filenames (`recovery-runbook.md`, `architecture.md`, `lessons-learned.md`) and numbered lifecycle files exist, the numbered file holds detailed procedures and the baseline file links directly to it as the canonical source to prevent drift.

# Enterprise AI Platform Engineering

A phase-wise modular monorepo for designing, building, testing, breaking, recovering, and documenting an enterprise-grade AI platform one architectural layer at a time.

> **Immediate Scope:** **Phases 01–13** (independent layer construction, practical learning, and validation). **Phases 14–17** are deferred until all 13 core layers are validated.  
> **Common Guiding Principle:** `Understand → Design → Build → Test → Break → Recover → Validate → Document`

## Platform Architecture

![13-Layer Platform Architecture and Deferred Integration Scope](docs/diagrams/platform-architecture-layers.svg)

*Source: [platform-architecture-layers.html](docs/diagrams/platform-architecture-layers.html) · [ARCHITECTURE.md](ARCHITECTURE.md)*

## Phase Execution Lifecycle

![Phase Execution Lifecycle for Phases 01 to 13](docs/diagrams/phase-execution-lifecycle.svg)

*Source: [phase-execution-lifecycle.html](docs/diagrams/phase-execution-lifecycle.html) · [ROADMAP.md](ROADMAP.md)*

## Build Scope Summary

- **Active Build Scope (Phases 01–13):**
  1. `01-api-gateway-ingress` — API Gateway and Ingress
  2. `02-compute-runtime` — Compute and Runtime
  3. `03-workflow-orchestration` — Workflow Orchestration
  4. `04-state-agent-memory` — State and Agent Memory Management
  5. `05-messaging-events` — Messaging and Event Processing
  6. `06-caching-performance` — Caching and Performance Optimization
  7. `07-data-ingestion-rag` — Data Ingestion, Enterprise Knowledge and RAG
  8. `08-model-inference-routing` — Model Inference and Intelligent Routing
  9. `09-agent-runtime-tools` — Agent Runtime and Tool Execution
  10. `10-security-governance` — Security, AI Governance and Runtime Guardrails
  11. `11-observability-agentops` — Observability, AgentOps, Evaluation and LLMOps
  12. `12-reliability-disaster-recovery` — Reliability, Failover and Disaster Recovery
  13. `13-finops` — FinOps and Cost Optimization
- **Deferred Phases (Phases 14–17):**
  - `14-platform-integration` — Cross-layer platform integration
  - `15-ai-sdlc-integration` — AI SDLC application integration
  - `16-e2e-failure-resilience` — End-to-end failure and resilience validation
  - `17-production-readiness-review` — Enterprise architecture and production-readiness review

See [ROADMAP.md](ROADMAP.md) for each phase's guiding principle and target tag.

## Repository Structure

```text
Enterprise-AI-Platform-Engineering/
├── README.md
├── ROADMAP.md
├── ARCHITECTURE.md
├── Makefile
├── pyproject.toml
├── .env.example
├── .gitignore
├── phases/          # 13 active architecture layers (01-13) + 4 deferred phases (14-17)
├── reference-app/   # Simple enterprise service request application
├── shared/          # Reusable utilities, contracts, and common libraries
├── datasets/        # Common synthetic datasets
├── scripts/         # Project-wide automation
├── docs/            # Overall architecture, diagrams, and engineering standards
├── reports/         # Consolidated validation and maturity reports
└── .github/
    └── workflows/   # Automated testing and deployment pipelines
```

## Environment Strategy (8 GB RAM Mac Friendly)

Run only the dependencies required for the active phase:

| Environment | Purpose |
| :--- | :--- |
| **Local Python** | Application logic, contracts, and unit testing (`uv` / `pytest`) |
| **Docker / Colima** | Container-based execution with conservative resource allocation |
| **LocalStack** | Supported AWS service simulation per active phase |
| **AWS Sandbox** | Actual AWS service behavior, chaos, and failover validation |

## Quick Start

1. Copy `.env.example` to `.env` and adjust settings for your active phase.
2. Inspect available commands:
   ```bash
   make help
   ```
3. Run unit tests locally without containers:
   ```bash
   make test-unit
   ```
4. Work on a specific phase (for example, Phase 01):
   ```bash
   git checkout -b phase/01-api-gateway-ingress
   make phase-validate PHASE=01-api-gateway-ingress
   ```

## Git Branching Strategy

- `main`: Completed, validated, and tagged phases only.
- `phase/<XX>-<layer-name>`: Active phase development branch.
- After passing the phase completion checklist in `reports/phase-assessment.md`, merge into `main` and create a corresponding version tag (e.g., `v0.1.0-phase-01`).

## Phase Completion Criteria

Every phase independently includes and verifies:

- [ ] Functional validation
- [ ] Negative and boundary testing
- [ ] Edge case simulation
- [ ] Controlled failure injection
- [ ] Recovery validation
- [ ] Basic security controls
- [ ] Logging and metrics
- [ ] Cost considerations
- [ ] Measurable acceptance criteria
- [ ] Test execution results and learning documentation
- [ ] Infrastructure automation and cleanup verified

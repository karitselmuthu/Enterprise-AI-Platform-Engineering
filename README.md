# Enterprise AI Platform Engineering

A phase-wise modular monorepo for designing, building, testing, breaking, recovering, and documenting an enterprise-grade AI platform one architectural layer at a time.

> **Platform Status:** **Phases 01–17** are implemented, validated, and tagged (`v0.1.0-phase-01` .. `v0.17.0-phase-17`). Phase 17 Enterprise PRR verdict is **`CONDITIONAL_APPROVAL`** for AWS Sandbox / Local Reference Platform and **`BLOCKED`** for Multi-Region Production until open items **`PRR-01..05`** are resolved (`APPROVED` once blockers are closed/waived).  
> **Common Guiding Principle:** `Understand → Design → Build → Test → Break → Recover → Validate → Document`

## Platform Architecture

![17-Phase Enterprise AI Platform Architecture](docs/diagrams/platform-architecture-layers.svg)

*Source: [platform-architecture-layers.html](docs/diagrams/platform-architecture-layers.html) · [ARCHITECTURE.md](ARCHITECTURE.md)*

## Phase Execution Lifecycle

![Phase Execution Lifecycle for Phases 01 to 13](docs/diagrams/phase-execution-lifecycle.svg)

*Source: [phase-execution-lifecycle.html](docs/diagrams/phase-execution-lifecycle.html) · [ROADMAP.md](ROADMAP.md)*

## Build Scope Summary

- **Core Architecture Layers (Phases 01–13 — Local Validated, `v0.1.0-phase-01` .. `v0.13.0-phase-13`):**
  1. `01-api-gateway-ingress` — API Gateway and Ingress (`v0.1.0-phase-01`)
  2. `02-compute-runtime` — Compute and Runtime (`v0.2.0-phase-02`)
  3. `03-workflow-orchestration` — Workflow Orchestration (`v0.3.0-phase-03`)
  4. `04-state-agent-memory` — State and Agent Memory Management (`v0.4.0-phase-04`)
  5. `05-messaging-events` — Messaging and Event Processing (`v0.5.0-phase-05`)
  6. `06-caching-performance` — Caching and Performance Optimization (`v0.6.0-phase-06`)
  7. `07-data-ingestion-rag` — Data Ingestion, Enterprise Knowledge and RAG (`v0.7.0-phase-07`)
  8. `08-model-inference-routing` — Model Inference and Intelligent Routing (`v0.8.0-phase-08`)
  9. `09-agent-runtime-tools` — Agent Runtime and Tool Execution (`v0.9.0-phase-09`)
  10. `10-security-governance` — Security, AI Governance and Runtime Guardrails (`v0.10.0-phase-10`)
  11. `11-observability-agentops` — Observability, AgentOps, Evaluation and LLMOps (`v0.11.0-phase-11`)
  12. `12-reliability-disaster-recovery` — Reliability, Failover and Disaster Recovery (`v0.12.0-phase-12`)
  13. `13-finops` — FinOps and Cost Optimization (`v0.13.0-phase-13`)
- **Integration, Resilience & Production Readiness (Phases 14–17 — Validated & Tagged, `v0.14.0-phase-14` .. `v0.17.0-phase-17`):**
  - `14-platform-integration` — Cross-layer platform integration (`Gate E`, `v0.14.0-phase-14`)
  - `15-ai-sdlc-integration` — AI SDLC platform integration (`Gate F` mock/local, `v0.15.0-phase-15`; AWS Sandbox verified)
  - `16-e2e-failure-resilience` — End-to-end failure and resilience validation (`v0.16.0-phase-16`; Local `16/16` + AWS `ap-south-1`/`ap-southeast-1`, `93` destroyed in initial Run 1 -> `106` destroyed in Runs 2/3 after adding `budget_adapter_sandbox.tf`)
  - `17-production-readiness-review` — Enterprise architecture and production-readiness review (`v0.17.0-phase-17`; **`CONDITIONAL_APPROVAL`** sandbox / **`BLOCKED`** multi-region prod; `9 destroyed`)
- **Tracked Risk Register (`PRR-01..05`):**
  - **`PRR-01` (`CRITICAL`, `OPEN`, Prod Blocker):** Route 53 5-state Private DNS failover (`83.72s` failover, `0.32s` failback) and AWS FIS data-plane drops (`EXPro8YKgBdeRcxVvA`, `EXPGbXTmBbykopfZcv`, `EXPhik7UB5qFqFPB4W`) **PASSED** in Phase 16 AWS runs (and `.github/workflows/aws-sandbox-drills.yml` runs metric-driven DNS drills + FIS). Production triage uses Claude on Bedrock (`global.anthropic.claude-sonnet-4-6`, synthetic data only) with code-enforced ordering (Ollama is supported for local development only and is not a production dependency); live Bedrock remains **BLOCKED** pending Anthropic use-case form submission on the AWS account (`ResourceNotFoundException`).
  - **`PRR-02` (`MEDIUM`, `OPEN`):** Request AWS Service Quotas Lambda concurrency increase (`10 -> >= 100`, `L-B99A9384`) and re-enable `reserved_concurrent_executions` (`CKV_AWS_115`).
  - **`PRR-03` (`MEDIUM`, `MITIGATED`):** Scoped `aws_budgets_budget_action` (`fae8ea00-acb3-4101-8875-451d053fbc74`) verified: `sandbox_provisioner_role` receives `explicitDeny` on `Create*` while `sandbox_cleanup_role` retains teardown permissions (`Delete*`).
  - **`PRR-04` (`HIGH`, `MITIGATED`):** Phase 14 screens retrieved RAG passages via Phase 10 `/guardrails/input` before Phase 08 inference to block indirect document prompt injection (`PROMPT_INJECTION_DETECTED`); standalone Phase 07 retrieval assumes upstream screening.
  - **`PRR-05` (`MEDIUM`, `OPEN`, Prod Blocker):** Phase 15 golden set (`evals/golden-set.json`) runs against mock completions and hash embeddings in CI; live Bedrock and live OpenSearch evaluation remain pending for production sign-off.

See [ROADMAP.md](ROADMAP.md), [docs/architecture-summary.md](docs/architecture-summary.md), and [reports/platform-maturity-matrix.md](reports/platform-maturity-matrix.md) for verified counts, release tags, and benchmark scope.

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
├── phases/          # 13 core architecture layers (01-13) + integration/AI SDLC/resilience/PRR (14-17)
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

Every completed phase (`v0.1.0-phase-01` .. `v0.17.0-phase-17`) independently includes and verifies:

- [x] Functional validation (`shared/tests`, `reference-app/tests`, `phases/01..17`, and `tests/boundary`)
- [x] Negative and boundary testing
- [x] Edge case simulation
- [x] Controlled failure injection
- [x] Recovery validation
- [x] Basic security controls (`ruff`, `semgrep`, `gitleaks`, `trivy`, `checkov` DevSecOps gate)
- [x] Logging and metrics
- [x] Cost considerations (`13-finops` + AWS Budgets caps in Phases `15`–`17`)
- [x] Measurable acceptance criteria
- [x] Test execution results and learning documentation
- [x] Infrastructure automation and cleanup verified (`terraform destroy` verified on AWS Sandbox `15`–`17`)
- [ ] Multi-region production sign-off cleared (**`BLOCKED`** pending `PRR-01` Bedrock Claude triage activation/validation with code-enforced ordering, `PRR-05` live Bedrock/OpenSearch golden evals beyond CI mocks, `PRR-02` Lambda concurrency quota increase, and Phase 07 live OpenSearch cluster validation outside `$15` sandbox cap; `PRR-03` Budget Action & `PRR-04` document injection screening mitigated)

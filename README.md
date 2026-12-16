# Enterprise AI Platform Engineering

A phase-wise modular monorepo for designing, building, deploying, breaking, and recovering an enterprise-grade AI platform one architectural layer at a time.

## Platform Architecture

![15-Phase Modular Platform Architecture](docs/diagrams/platform-architecture.svg)

*Source: [platform-architecture.html](docs/diagrams/platform-architecture.html) · [ARCHITECTURE.md](ARCHITECTURE.md)*

## Phase Delivery Lifecycle

![Phase Delivery and Resilience Lifecycle](docs/diagrams/phase-delivery-lifecycle.svg)

*Source: [phase-delivery-lifecycle.html](docs/diagrams/phase-delivery-lifecycle.html) · [ROADMAP.md](ROADMAP.md)*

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
├── phases/          # 15 independent architecture layer implementations
├── reference-app/   # Simple enterprise service request application
├── shared/          # Reusable utilities, contracts, and common libraries
├── datasets/        # Common synthetic datasets
├── scripts/         # Project-wide automation
├── docs/            # Overall architecture and engineering standards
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

Every phase must pass (or explicitly document exceptions for) the 14-point checklist tracked in each phase's `reports/phase-assessment.md`:

- [ ] Business requirement understood
- [ ] Architecture documented
- [ ] Infrastructure automated
- [ ] Implementation completed
- [ ] Unit and integration tests passed
- [ ] Negative and edge cases validated
- [ ] Dependency failures simulated
- [ ] Failover and recovery verified
- [ ] Security controls validated
- [ ] Performance measured
- [ ] Cost assessed
- [ ] Infrastructure cleanup verified
- [ ] Lessons learned documented
- [ ] Test evidence recorded

# Git Branching Strategy

| Branch | Purpose |
| :--- | :--- |
| `main` | Completed, validated, and tagged phases |
| `phase/01-api-gateway-ingress` | Phase 01 development (`Merged` -> `v0.1.0-phase-01`) |
| `phase/02-compute-runtime` | Phase 02 development (`Merged` -> `v0.2.0-phase-02`) |
| `phase/03-workflow-orchestration` | Phase 03 development (`Merged` -> `v0.3.0-phase-03`) |
| `phase/04-state-agent-memory` | Phase 04 development (`Merged` -> `v0.4.0-phase-04`) |
| `phase/05-messaging-events` | Phase 05 development (`Merged` -> `v0.5.0-phase-05`) |
| `phase/06-caching-performance` | Phase 06 development (`Merged` -> `v0.6.0-phase-06`) |
| `phase/07-data-ingestion-rag` | Phase 07 development (`Merged` -> `v0.7.0-phase-07`) |
| `phase/08-model-inference-routing` | Phase 08 development (`Merged` -> `v0.8.0-phase-08`) |
| `phase/09-agent-runtime-tools` | Phase 09 development (`Merged` -> `v0.9.0-phase-09`) |
| `phase/10-security-governance` | Phase 10 development (`Merged` -> `v0.10.0-phase-10`) |
| `phase/11-observability-agentops` | Phase 11 development (`Merged` -> `v0.11.0-phase-11`) |
| `phase/12-reliability-disaster-recovery` | Phase 12 development (`Merged` -> `v0.12.0-phase-12`) |
| `phase/13-finops` | Phase 13 development (`Merged` -> `v0.13.0-phase-13`) |
| `phase/14-platform-integration` | Phase 14 Gate E integration (`Merged` -> `v0.14.0-phase-14`) |
| `phase/15-ai-sdlc-integration` | Phase 15 Gate F AI SDLC integration (`Merged` -> `v0.15.0-phase-15`) |
| `phase/16-e2e-failure-resilience` | Phase 16 E2E Failure & Resilience Validation (`Merged` -> `v0.16.0-phase-16`) |
| `phase/17-production-readiness-review` | Phase 17 Enterprise Architecture & Production-Readiness Review (`Merged` -> `v0.17.0-phase-17`) |

## Workflow

1. Create the phase branch from an up-to-date `main`:
   ```bash
   git checkout main && git pull
   git checkout -b phase/<XX>-<layer-name>
   ```
2. Develop, test, inject failures, run DevSecOps scans (`make security-scan`), run newly unlocked boundary tests (`make test-boundary`), and complete `phases/<phase>/reports/phase-assessment.md`.
3. Update all root `docs/` and `reports/` tracking files (`architecture-summary.md`, `branching-strategy.md`, `devsecops-tool-matrix.md`, `integration-boundaries.md`, `reports/platform-maturity-matrix.md`, `ROADMAP.md`) plus `phases/14-platform-integration/`.
4. Verify cleanup (`./phases/<phase>/scripts/destroy.sh`) and run repository validation (`./scripts/validate-repo-structure.sh`).
5. Merge into `main` after all checks pass and create the corresponding version tag (`v0.<X>.0-phase-<XX>`).

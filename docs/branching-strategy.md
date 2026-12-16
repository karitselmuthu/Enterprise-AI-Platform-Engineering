# Git Branching Strategy

| Branch | Purpose |
| :--- | :--- |
| `main` | Completed, validated, and tagged phases |
| `phase/01-api-gateway-ingress` | Phase 1 development |
| `phase/02-compute-runtime` | Phase 2 development |
| `phase/03-workflow-orchestration` | Phase 3 development |
| `phase/<XX>-<layer-name>` | Subsequent phase development |

## Workflow

1. Create the phase branch from an up-to-date `main`:
   ```bash
   git checkout main && git pull
   git checkout -b phase/01-api-gateway-ingress
   ```
2. Develop, test, inject failures, and complete `reports/phase-assessment.md`.
3. Verify cleanup (`./phases/<phase>/scripts/destroy.sh`) and run repository validation (`./scripts/validate-repo-structure.sh`).
4. Merge into `main` via fast-forward or merge commit after all checks pass.
5. Tag the milestone on `main`:
   ```bash
   git tag -a v0.1.0-phase-01 -m "Complete Phase 01: API Gateway & Ingress"
   ```

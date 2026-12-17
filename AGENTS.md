# Repository Agent Instructions

## Diagrams & Documentation

- All architecture, lifecycle, and data-flow diagrams in `README.md`, `ARCHITECTURE.md`, and `phases/*/docs/` must be authored with the `diagram-design` skill (`~/.agents/skills/diagram-design/SKILL.md`).
- Store diagram HTML sources and exported SVGs under `docs/diagrams/` (or `phases/<phase>/docs/diagrams/`), verify them with `self_check.py` and `verify_geometry.py`, and embed the exported `.svg` in Markdown rather than using ASCII art or raw Mermaid blocks.
- This repository pins the `default` editorial profile via `.diagram-design`.

## Local Testing, Swagger UI & Input Parameters (Enforced During Build)

Whenever implementing any new or existing phase (`phases/<phase>/`):
- **Swagger / OpenAPI ergonomics during development (Step 09):** Every Pydantic request model must define `json_schema_extra={"example": ...}` with valid sample values matching all constraints/enums, and every FastAPI route must define a clear `summary` (and `description` where needed) stating required auth headers/roles/scopes and warning about any state-mutating or fault-triggering side effects (such as drain, shutdown, circuit-break, or fault injection endpoints).
- **Standalone `LOCAL_TESTING.md` built alongside the code (Steps 09–10):** Create and maintain `phases/<phase>/LOCAL_TESTING.md` during phase development (never defer to post-completion cleanup) documenting: (1) safe endpoint/Swagger execution order, (2) required headers and auth/JWT claims, (3) every request parameter with allowed types, bounds, enums, and sample payloads, (4) fault-triggering inputs and environment variable overrides, and (5) exact `curl`/local/container/LocalStack commands.

## DevSecOps Tool Matrix (Enforced During Build & CI)

Whenever implementing or modifying any phase, integrate and verify the four primary DevSecOps pillars defined in `docs/devsecops-tool-matrix.md`:
- **SAST:** Ensure Python code passes `semgrep` (`--metrics=off`) and `gitleaks` without hardcoded secrets or unsafe patterns.
- **SCA:** Keep dependencies declared in `pyproject.toml` / `uv.lock` and verify with `trivy fs --scanners vuln`.
- **Container Security:** Harden every `Dockerfile` and Terraform ECR/ECS config so `trivy config` / `checkov` and `trivy image` pass cleanly.
- **CWPP:** Apply least-privilege runtime hardening in `Dockerfile`/Terraform (non-root user, resource caps, immutable tags) and align AWS Sandbox / Phase 10 telemetry with GuardDuty Runtime Monitoring + Inspector.
- Run `./scripts/devsecops-scan.sh` (`make security-scan`) before committing phase deliverables.

## 3-Level Testing & Phase Boundary Integration

Follow the 3-level test strategy and 12-boundary / Gate A–F matrix defined in `docs/engineering-standards.md` and `docs/integration-boundaries.md`:
- **Inside a phase (`phases/<phase>/tests/`):** Always validate the active layer independently.
- **At each phase completion (`tests/boundary/`, `phases/14-platform-integration/`, & root `docs/`/`reports/`):** Document the layer's interface contract in `phases/14-platform-integration/docs/interface-contracts.md`, implement and run any newly unlocked Level-2 boundary tests (and applicable Gate A–D) via `make test-boundary`, record outcomes in `phases/14-platform-integration/reports/integration-test-results.md`, and update all root `docs/` files (`architecture-summary.md`, `branching-strategy.md`, `devsecops-tool-matrix.md`, `integration-boundaries.md`) plus `reports/platform-maturity-matrix.md` and `ROADMAP.md` before merging to `main`.
- **Full platform (`Phase 14`) & AI SDLC (`Phase 15`):** Consolidate full Gate E–F end-to-end suites in Phases 14–15.

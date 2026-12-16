# Engineering Standards

## 1. Common Guiding Principle

Every phase follows the same disciplined loop:

`Understand → Design → Build → Test → Break → Recover → Validate → Document`

## 2. Mandatory Documentation Principles

Every phase under `phases/` must maintain the following documents and explicitly answer each question:

| Document | Location | Question It Must Answer |
| :--- | :--- | :--- |
| Problem statement | `docs/problem-statement.md` | Why do we need this layer? |
| Architecture | `docs/architecture.md` | How does this layer work? |
| Design decisions | `docs/design-decisions.md` | Why was this service selected? |
| Edge cases | `docs/edge-cases.md` | What unexpected situations can occur? |
| Failover strategy | `docs/failover-strategy.md` | What happens when a dependency fails? |
| Recovery runbook | `docs/recovery-runbook.md` | How do we restore normal operations? |
| Cost analysis | `docs/cost-analysis.md` | What is the operational cost? |
| Lessons learned | `docs/lessons-learned.md` | What did practical implementation teach us? |
| Test results | `reports/test-results.md` | What evidence proves the implementation works? |
| Phase assessment | `reports/phase-assessment.md` | Are we ready to proceed? |

In addition, `reports/failure-analysis.md` captures failure-injection experiments and root-cause observations.

### Visual Diagrams Standard

- All visual diagrams in `README.md`, `ARCHITECTURE.md`, and phase `docs/` are generated using `diagram-design` (pinned to `profile: default` in `.diagram-design`).
- Store self-contained `.html` sources and exported `.svg` files in `docs/diagrams/` (or `phases/<phase>/docs/diagrams/`) and embed the `.svg` directly in Markdown rather than ASCII/Mermaid diagrams.

### Local Testing & Input Parameters Standard

- **Built during phase development (Steps 09–10):** Every phase must maintain a standalone `LOCAL_TESTING.md` authored alongside `src/`—never deferred until after validation—documenting safe endpoint/Swagger UI execution order, exact input parameters, required headers/auth claims, allowed enum/boundary values, fault-triggering inputs, and environment overrides separately from architecture/design docs.
- **OpenAPI / Swagger UI ergonomics:** Every FastAPI Pydantic request model must include `json_schema_extra={"example": ...}` with valid defaults, and every route must carry a concise `summary` identifying required auth/roles/scopes and any state-mutating or fault-triggering side effects (e.g., `/drain`, shutdown, or fault toggles).

### DevSecOps Tool Matrix Standard

Every phase integrates the repository's 4-pillar DevSecOps matrix documented in [devsecops-tool-matrix.md](devsecops-tool-matrix.md):

1. **SAST:** `semgrep` (`--metrics=off`) + `ruff` + `gitleaks` on application and IaC code during development and CI.
2. **SCA:** `trivy fs --scanners vuln` against `pyproject.toml`, `uv.lock`, and phase manifests.
3. **Container Security:** `trivy config` + `checkov` on Dockerfiles/Terraform and `trivy image` on built phase images.
4. **CWPP (Cloud Workload Protection Platform):** Build-time container/ECS/IAM workload hardening locally + AWS GuardDuty Runtime Monitoring & Amazon Inspector during AWS Sandbox / Phase 10 runtime verification.

### 3-Level Testing Strategy

Tests are organized into three intentional scopes rather than forcing consecutive phase-to-phase chains:

1. **Level 1 — Inside a Phase (`phases/<phase>/tests/`):** Verify that components inside a single architecture layer work together across all 9 categories (`unit`, `integration`, `negative`, `edge_cases`, `failure_injection`, `failover`, `recovery`, `performance`, `security`).
2. **Level 2 — At a Phase Boundary (`tests/boundary/`):** Verify real contracts and error propagation *only* when two built phases share an interface (run via `make test-boundary`):
   - `01 API Gateway + 02 Compute Runtime`: Valid requests reach the workload (`202` -> `200`); unauthorized/invalid requests are rejected before reaching the workload while preserving `X-Correlation-ID` and structured errors.
   - `02 Compute Runtime + 03 Workflow Orchestration`: Workflows invoke real runtime tasks and handle runtime failures (`503` -> retry/exhaustion) and timeouts (`504` -> `TIMED_OUT`) cleanly.
3. **Level 3 — Full Platform & AI SDLC (`Phases 14–15`):** Run the full cross-layer integration suite in Phase 14 once all 13 layers exist, then integrate the AI SDLC application in Phase 15.

## 3. Environment Strategy (8 GB RAM Mac)

To keep memory usage predictable on an 8 GB RAM Mac:

1. Run **Local Python** (`uv run pytest`) for fast logic, schema, and unit tests before starting containers.
2. Start **Colima** with capped resources (`make colima-start`: 2 CPUs, 3 GiB RAM) only when testing containerized workloads or LocalStack.
3. Scope **LocalStack** `SERVICES` in each phase's `infrastructure/localstack/` configuration to only the AWS services required by that phase.
4. Validate real AWS service quotas, IAM boundaries, and failover behavior in an isolated **AWS Sandbox** account, then run `destroy.sh` immediately after capturing evidence.

## 4. Phase Completion Criteria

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
- [ ] `LOCAL_TESTING.md`, Swagger UI examples, and endpoint side-effect summaries completed during build
- [ ] DevSecOps Tool Matrix checks run (SAST, SCA, Container/IaC Security, and CWPP posture/AWS parity documented)

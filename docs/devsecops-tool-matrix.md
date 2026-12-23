# DevSecOps Tool Matrix

This project integrates four primary DevSecOps security pillars across every phase's development lifecycle (`Understand → Design → Build → Test → Break → Recover → Validate → Document`), designed to remain lightweight on an **8 GB RAM Mac** while matching **AWS enterprise runtime controls**.

## 1. Primary 4-Pillar Tool Matrix

| Pillar | Purpose | Local / CI Tooling (Shift-Left) | Container / IaC Artifact Checks | AWS Sandbox & Phase 10 Equivalent |
| :--- | :--- | :--- | :--- | :--- |
| **SAST** (Static Application Security Testing) | Detect insecure code patterns, injection risks, unsafe deserialization, and hardcoded secrets in Python source before commit | `semgrep` (`--config p/default --metrics=off`) + `ruff` + `gitleaks` (`--redact`) | Scanned across `shared/`, `reference-app/`, `phases/*/src/`, and CI | Amazon Inspector Code Security / Amazon Q Developer security review |
| **SCA** (Software Composition Analysis) | Identify known CVEs and license/supply-chain risks in `pyproject.toml`, `uv.lock`, and phase packages | `trivy fs --scanners vuln` (plus optional `osv-scanner`) | Verifies pinned/locked dependencies in `uv.lock` and phase containers | Amazon Inspector package scanning |
| **Container Security** | Harden `Dockerfile` and Terraform ECR/ECS definitions; scan built container images for OS and Python CVEs before push | `trivy config`, `checkov` (Dockerfiles & Terraform), `trivy image` (`--with-image` when Colima/Docker is running) | Non-root user expectations, immutable ECR tags, image CVE gate | Amazon ECR Enhanced Scanning (Inspector) |
| **CWPP** (Cloud Workload Protection Platform) | Detect runtime behavioral threats, anomalous processes/syscalls, privilege escalation, and workload drift on running compute | **Build-time workload hardening:** non-root container posture, dropped capabilities, memory caps (`256m`–`512m`), verified by `checkov` / `trivy config` | Terraform ECS/EKS task definitions, IAM least-privilege roles, read-only rootfs checks | **Amazon GuardDuty Runtime Monitoring** (ECS Fargate / EKS / EC2) + **Amazon Inspector** continuous workload assessment |

> **Important CWPP boundary:** SAST, SCA, and static Container/IaC scanning run locally in the IDE and in GitHub Actions CI before code merges. **CWPP** is a **runtime** workload layer: locally we validate the workload hardening prerequisites in `Dockerfile` and Terraform, while live CWPP runtime telemetry and threat detection run in the **AWS Sandbox** and are implemented in depth in **Phase 10 (`10-security-governance`)**.

---

## 2. Where Each Pillar Integrates in Every Phase

| Lifecycle Step | Integrated DevSecOps Activity |
| :--- | :--- |
| **Step 09 (Build)** | Write code passing `ruff` + `semgrep` (SAST); pin dependencies in `pyproject.toml` / `uv.lock` for `trivy fs` (SCA); harden `Dockerfile` and Terraform IAM/ECR/ECS configs (Container Security & CWPP workload posture). |
| **Step 10 (Execution)** | When running containers via Colima (`make colima-start`), run `make container-scan PHASE=<phase>` to scan the built image with `trivy image`. |
| **Step 12 (Testing)** | Run `./scripts/devsecops-scan.sh` (or `make security-scan`) alongside `./phases/<phase>/scripts/validate.sh`, plus phase `tests/security/` tests. |
| **CI/CD (`.github/workflows/ci.yml`)** | Automated `devsecops-matrix` job executes SAST (`semgrep`), SCA (`trivy fs`), IaC/Dockerfile/GHA misconfiguration (`checkov` without `--soft-fail`), and Phase 01–17 Docker image scans (`trivy image`) on pushes to `main`/`phase/*` and PRs. |
| **AWS Sandbox Drills (`.github/workflows/aws-sandbox-drills.yml`)** | Manual `workflow_dispatch` OIDC pipeline deploys temporary Phase 16 multi-region sandbox, drives Route 53 failover & failback via CloudWatch `put-metric-data` + polls resolved IPs, runs AWS FIS + live provider checks, uploads artifacts, and verifies `if: always()` `terraform destroy` (`0` remaining resources). |
| **AWS Sandbox & Phase 10** | Enable Amazon ECR `scan_on_push` / Enhanced Scanning and **GuardDuty Runtime Monitoring + Inspector** (CWPP) during controlled AWS sandbox verification before `destroy.sh`. |

---

## 3. Running Locally (8 GB Mac Safe)

```bash
# 1. Check installed DevSecOps scanners
./scripts/check-env.sh

# 2. Run SAST + SCA + Secrets + IaC/Dockerfile checks (no Docker/Colima required)
make security-scan

# 3. Also build & scan a specific phase container image (requires Colima/Docker running)
make colima-start
make container-scan PHASE=05-messaging-events
make colima-stop
```

Scan artifacts (`SARIF` / `JSON` + `summary.txt`) are written to `.security-reports/` (gitignored).

---

## 4. Completed Phase DevSecOps Posture Roll-Up

| Phase | Hardened Container & IaC Posture Verified | Latest Local Scan Status |
| :--- | :--- | :--- |
| `01-api-gateway-ingress` | Non-root `appuser`, `HEALTHCHECK`, scoped JWT/logging redaction, `365d` logs, `create_before_destroy` API Gateway | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `02-compute-runtime` | Non-root `appuser`, `HEALTHCHECK`, ECR `scan_on_push=true`, `IMMUTABLE` tags, ECS `containerInsights=enabled`, `365d` logs | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `03-workflow-orchestration` | Non-root `appuser`, `HEALTHCHECK`, Step Functions `365d` CloudWatch Logs, tracing & scoped IAM | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `04-state-agent-memory` | Non-root `appuser`, `HEALTHCHECK`, DynamoDB `PITR`, `SSE`, `TTL`, `365d` logs, memory secret redaction | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `05-messaging-events` | Non-root `appuser`, `HEALTHCHECK`, SQS + DLQ `sqs_managed_sse_enabled`, `365d` logs, scoped IAM | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `06-caching-performance` | Non-root `appuser`, `HEALTHCHECK`, DynamoDB PITR/SSE, SSM TTL param, `365d` logs, ElastiCache Serverless (`Valkey`, gated), scoped IAM | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `07-data-ingestion-rag` | Non-root `appuser`, `HEALTHCHECK`, S3 `KMS CMK` (`bucket_key_enabled`), Public Access Block, `365d` logs, gated OpenSearch HTTPS/TLS1.2, scoped IAM | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `08-model-inference-routing` | Non-root `appuser`, `HEALTHCHECK`, SSM routing params, `365d` logs, scoped `bedrock:InvokeModel` IAM, prompt log redaction | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `09-agent-runtime-tools` | Non-root `appuser`, `HEALTHCHECK`, DynamoDB PITR/SSE sessions, `365d` logs, scoped `lambda:InvokeFunction` IAM, consequential approval gate | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `10-security-governance` | Non-root `appuser`, `HEALTHCHECK`, KMS CMK rotation, KMS-encrypted Secrets Manager & `365d` logs, scoped IAM, fail-closed policy/redaction | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `11-observability-agentops` | Non-root `appuser`, `HEALTHCHECK`, KMS CMK encrypted `365d` logs, X-Ray sampling, credential/PII trace redactor | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `12-reliability-disaster-recovery` | Non-root `appuser`, `HEALTHCHECK`, S3 KMS + versioning + public block, DynamoDB PITR + KMS, Route53 probe, SHA-256 backup verification | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `13-finops` | Non-root `appuser`, `HEALTHCHECK`, KMS CMK `365d` logs, CloudWatch 80% alarm, AWS Budgets monthly cap, mandatory allocation tag check | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `14-platform-integration` | Non-root `appuser`, `HEALTHCHECK`, KMS CMK rotation, KMS-encrypted S3 (`bucket_key_enabled`, public block), DynamoDB PITR/KMS, SQS SSE, `365d` KMS logs | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `15-ai-sdlc-integration` | Non-root `appuser`, `HEALTHCHECK`, KMS CMK rotation, CodeBuild non-privileged SSE + KMS logs (`365d`), S3 SSE-KMS/versioning/public block, scoped IAM | `ruff`/`gitleaks`/`trivy fs`/`trivy config`/`checkov` clean (`0` failed); CI image scan wired |
| `16-e2e-failure-resilience` | Non-root `appuser`, `HEALTHCHECK`, `AWS_IAM` HTTP API routes, KMS CMK rotation, SQS DLQ, DynamoDB PITR/KMS/TTL, S3 SSE-KMS/versioning/7d lifecycle, `365d` CloudWatch KMS logs | `ruff`/`gitleaks`/`trivy fs`/`trivy config` clean; CI image scan wired |
| `17-production-readiness-review` | Non-root `appuser`, `HEALTHCHECK`, scoped PRR IAM auditor role/policy, KMS CMK rotation, `365d` CloudWatch KMS logs, CloudWatch Alarm + Dashboard, AWS Budgets `$15` alert | `ruff`/`gitleaks`/`trivy fs`/`trivy config` clean; CI image scan wired |

---

## 5. Checkov Triage Summary (Phases `01–15` & GitHub Actions)

CI enforces `checkov` across Dockerfiles, Terraform, and GitHub Actions **without `--soft-fail`**:

- **GitHub Actions (`CKV2_GHA_1` & `CKV_GHA_7`):** `.github/workflows/ci.yml` sets explicit top-level `permissions: { contents: read }`. `.github/workflows/aws-sandbox-drills.yml` scopes `permissions: { id-token: write, contents: read }` for OIDC and documents an inline `#checkov:skip=CKV_GHA_7` for its controlled `workflow_dispatch` `region` input (pinned/validated in Terraform).
- **Real IaC Hardening Applied (`phases/01`–`02`):** Upgraded CloudWatch Log Groups (`gateway_logs`, `runtime_logs`) to `retention_in_days = 365` (`CKV_AWS_338`) and added `lifecycle { create_before_destroy = true }` to Phase 01 `aws_api_gateway_rest_api.ingress` (`CKV_AWS_237`).
- **Justified Inline Suppressions (`phases/01`–`15`):** Remaining LocalStack-simulated dev resources carry resource-scoped `#checkov:skip=<ID>` justifications for: KMS log/ECR/DynamoDB CMKs (`CKV_AWS_158`, `CKV_AWS_136`, `CKV_AWS_119`, `CKV2_AWS_64` — implemented with real KMS CMKs & key policies in AWS Sandbox manifests), non-secret SSM parameters (`CKV2_AWS_34`), FastAPI-validated API Gateway request bodies (`CKV2_AWS_53`), Secrets Manager rotation Lambda (`CKV2_AWS_57`), local/ephemeral S3 buckets (`CKV_AWS_18`, `CKV_AWS_144`, `CKV2_AWS_61`, `CKV2_AWS_62`), and gated single-node sandbox OpenSearch (`CKV2_AWS_52`, `CKV2_AWS_59`).

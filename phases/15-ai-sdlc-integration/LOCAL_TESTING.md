# Local Testing Guide — Phase 15 (`15-ai-sdlc-integration` — Platform Side & Gate F)

> **Validation label:** Mock / local platform validation. Live AI SDLC runtime and live Ollama evaluation are deferred and plug into `src/application/contracts.py`.

## 1. Safe Swagger & Endpoint Execution Order (`:8015`)

1. `GET /health` — Read-only liveness check (`{"status": "healthy", "phase": "15-ai-sdlc-integration"}`).
2. `GET /ready` — Read-only readiness check verifying Phase `14` bridge mounted all `13` layers.
3. `POST /sdlc/candidates/submit` — Receives synthetic candidate, builds (`CodeBuild`/mock), stores immutable SHA-256 manifest in `S3`/mock, runs `EvaluationGate`, and optionally promotes (`auto_promote=true`).
4. `GET /sdlc/candidates/{candidate_id}` — Inspects run state (`submitted -> building -> evaluating -> approved/rejected -> promoted -> rolled_back | failed`), `manifest`, `evaluation_result`, and `evidence_links`.
5. `POST /sdlc/candidates/promote` — Explicitly promotes an `approved` candidate; returns `409 INVALID_STATE_TRANSITION` if not approved.
6. `POST /sdlc/candidates/rollback` — **(STATE-MUTATING RECOVERY)** Restores `active_version` to the prior known-good candidate (`422 ROLLBACK_FAILED` if impossible or faulted).
7. `POST /sdlc/triage/run` / `POST /sdlc/pipeline/execute` / `POST /sdlc/sre/incident-review` — Runs closed-loop Work Intake (`ordering.py`) -> Architect -> Coder -> QA -> Release -> SRE feedback across Phases `01`–`14`.
8. `GET /sdlc/status` — Read-only operational dashboard across mounted platform layers.
9. `POST /sdlc/faults/toggle` — **(STATE-MUTATING FAULT INJECTION)** Simulates faults in `"08" | "10" | "11" | "12" | "13" | "eval" | "s3" | "codebuild" | "iam"`. Reset `"fault_active": false` afterward.

## 2. Headers & Authentication

- Candidate routes (`/sdlc/candidates/submit`) and orchestration routes (`/sdlc/*`) propagate `X-Correlation-Id` (auto-generated if omitted).
- IAM/S3 access control can be faulted either via `"simulate_access_denied": true` or `POST /sdlc/faults/toggle` (`"target_phase": "iam"`).

## 3. Request Parameters, Bounds & Enums

### `CandidateSubmissionRequest` (`POST /sdlc/candidates/submit`)

| Field | Type | Default / Bounds | Constraints / Simulation Flags |
| :--- | :--- | :--- | :--- |
| `candidate_id` | `string` (required) | Length `1..64` | Unique per submission (`409` on duplicate) |
| `prompt_version`, `model_version` | `string` (required) | Length `1..64` | Recorded in immutable `ArtifactManifest` |
| `idempotency_key` | `string` (required) | Length `1..128` | Unique per request (`409` on duplicate) |
| `artifact_payload` | `object` | `{}` | Empty payload fails with `MALFORMED_ARTIFACT` |
| `evaluation_metrics` | `object \| null` | `null` | Needs `eval_score` (`0..1`), `groundedness` (`0..1`), `latency_ms` (`> 0`) |
| `auto_promote` | `boolean` | `false` | If `true` and eval passes, promotes automatically |
| `simulate_*` flags | `boolean` | `false` | `simulate_build_timeout`, `simulate_storage_unavailable`, `simulate_access_denied`, `simulate_malformed_artifact`, `simulate_promotion_failure` |

### `EvaluationGate` Thresholds (`src/application/evaluation.py`)

| Metric | Pass Threshold | Failure Code |
| :--- | :--- | :--- |
| `eval_score` | `>= 0.70` | `EVAL_THRESHOLD_FAILED` (`EVAL_MALFORMED_RESULT` if invalid/out of range) |
| `groundedness` | `>= 0.75` | `EVAL_THRESHOLD_FAILED` (`EVAL_MISSING_METRIC` if omitted) |
| `latency_ms` | `<= 350.0` | `EVAL_THRESHOLD_FAILED` |

## 4. Exact Execution, LocalStack & Verification Commands

```bash
# Start local FastAPI server (Swagger UI: http://127.0.0.1:8015/docs)
./phases/15-ai-sdlc-integration/scripts/run-local.sh

# Submit synthetic candidate
curl -sS -X POST http://127.0.0.1:8015/sdlc/candidates/submit \
  -H "Content-Type: application/json" \
  -d @phases/15-ai-sdlc-integration/fixtures/synthetic/candidate.json | jq

# Promote approved candidate & simulate rollback
curl -sS -X POST http://127.0.0.1:8015/sdlc/candidates/promote \
  -H "Content-Type: application/json" \
  -d '{"candidate_id":"cand-v1-5-0","approved_by":"qa-lead"}' | jq

curl -sS -X POST http://127.0.0.1:8015/sdlc/candidates/rollback \
  -H "Content-Type: application/json" \
  -d '{"reason":"Canary health alert"}' | jq

# Run smoke test, full 29-test suite, boundary regression, and DevSecOps scan
./phases/15-ai-sdlc-integration/scripts/smoke-test.sh
./phases/15-ai-sdlc-integration/scripts/validate.sh
uv run pytest tests/boundary -v
./scripts/devsecops-scan.sh --phase 15-ai-sdlc-integration

# Optional LocalStack (codebuild,s3,iam,logs) startup, Terraform apply, and cleanup
PLATFORM_ENV=localstack ./phases/15-ai-sdlc-integration/scripts/setup.sh
./phases/15-ai-sdlc-integration/scripts/deploy.sh
./phases/15-ai-sdlc-integration/scripts/destroy.sh
```

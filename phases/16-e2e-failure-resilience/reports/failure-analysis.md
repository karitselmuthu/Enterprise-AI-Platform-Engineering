# Failure Analysis — 16-e2e-failure-resilience

Record fault-injection experiments, observed failure behavior, blast radius, and corrective actions.

## Scenario Log (Passed Local & Live `ap-south-1` AWS Sandbox)

| ID | Fault Scenario | Trigger (Test Config / Fixture Only) | Expected Behavior | Observed Behavior (Local + AWS `ap-south-1`) | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| FI-01 | `transient_task_error` | `fail_attempts=1` (`<= max_retries=2`) | Step Functions `Retry` recovers without duplicate side effects | Local `attempts=2`, `COMPLETED`; AWS Step Functions `SUCCEEDED` (`attempts=2`, `recovered_via_retry=true`, S3 `aws:kms`) | **PASSED** |
| FI-02 | `exhausted_retries` | Persistent `TransientTaskError` across 3 attempts | Stops at `1 + max_retries` (`3`), sets `FAILED` (`RETRIES_EXHAUSTED`), zero S3 writes | Local `attempts=3`, `FAILED`; AWS Step Functions `FAILED` (`error: RETRIES_EXHAUSTED`), `artifact_written=false` | **PASSED** |
| FI-03 | `duplicate_request` | Identical `idempotency_key` + payload re-submitted | No duplicate Step Functions/task side effects (`side_effect_count=1`); payload change returns `409` | Local & AWS returned HTTP `200` `idempotent_replay=true`, `side_effect_count=1`; altered payload returned `409 IDEMPOTENCY_CONFLICT` | **PASSED** |
| FI-04 | `interrupted_execution` | `InterruptedExecutionError` raised after task checkpoint | Halts cleanly at `INTERRUPTED`; `/resume` finishes `PersistArtifactToS3` (`side_effect_count=1`) | Pre-resume `INTERRUPTED` (`artifact_written=false`); post-`/resume` `COMPLETED` (`resumed_from_checkpoint=true`, `side_effect_count=1`) in local & AWS | **PASSED** |
| FI-05 | `artifact_storage_failure` | `StorageUnavailableError` during `PersistArtifactToS3` | Step Functions `Catch` runs `CompensateAndFail` -> `FAILED`; `/resume` recovers when S3 is up | Local & AWS pre-state `FAILED` (`compensation_executed=true`); post-`/resume` `COMPLETED` with verified S3 artifact | **PASSED** |
| FI-06 | `denied_access` | `unauthorized-caller` / IAM `AccessDeniedError` | Fail-closed with `0` retries (`ACCESS_DENIED`), zero S3 objects, sanitized logs | Local & AWS Step Functions `FAILED` (`error: ACCESS_DENIED`), `artifact_written=false`, sensitive tokens scrubbed | **PASSED** |
| FI-07 | Test-config fault gate violation | Fault requested when `ALLOW_FAULT_INJECTION=false` or `PLATFORM_ENV=prod` | Rejected fail-closed before execution (`403 FAULT_INJECTION_DISABLED`) | Verified HTTP `403 FAULT_INJECTION_DISABLED` in both strict default and production-mode tests | **PASSED (Expected Rejection)** |

## Explicitly Deferred Disaster-Recovery Scenarios (Untested in Phase 16)

| Scenario | Reason Deferred | Tracking Phase / Control |
| :--- | :--- | :--- |
| AWS Fault Injection Service (FIS) AZ/EC2 network blackhole | Out of scope for application/workflow serverless sandbox; software fault config used instead | Future AWS FIS chaos extension |
| Multi-region Route53 active-active DNS failover | Single-region `ap-south-1` sandbox validated; DNS failover logic covered separately in Phase 12 local suite | Phase 12 (`12-reliability-disaster-recovery`) / Phase 17 review |
| Live `AI_SDLC_Setup` + local Ollama outage cascade | Live AI SDLC app & Ollama runtime remain deferred from Phases `15–16` | Post-Phase 17 runtime integration |

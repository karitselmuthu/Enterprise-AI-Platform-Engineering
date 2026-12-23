# Failure Analysis — 16-e2e-failure-resilience

Record fault-injection experiments, observed failure behavior, blast radius, and corrective actions.

## Scenario Log (Local + Live AWS Sandbox `ap-south-1` & `ap-southeast-1`)

| ID | Fault Scenario | Trigger | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| FI-01 | `transient_task_error` | `fail_attempts=1` (`<= max_retries=2`) | Step Functions `Retry` recovers without duplicate side effects | Local `attempts=2`, `COMPLETED`; AWS Step Functions `SUCCEEDED` (`attempts=2`, S3 `aws:kms`) | **PASSED** |
| FI-02 | `exhausted_retries` | Persistent `TransientTaskError` across 3 attempts | Stops at `3` attempts, sets `FAILED` (`RETRIES_EXHAUSTED`), zero S3 writes | Local & AWS Step Functions `FAILED` (`RETRIES_EXHAUSTED`), `artifact_written=false` | **PASSED** |
| FI-03 | `duplicate_request` | Identical `idempotency_key` + payload re-submitted | Zero duplicate SFN/task side effects; altered payload returns `409` | Local & AWS HTTP `200` `idempotent_replay=true`, `side_effect_count=1`; payload change `409` | **PASSED** |
| FI-04 | `interrupted_execution` | `InterruptedExecutionError` after task checkpoint | Halts at `INTERRUPTED`; `/resume` finishes `PersistArtifactToS3` | Pre-resume `INTERRUPTED`; post-`/resume` `COMPLETED` (`side_effect_count=1`) | **PASSED** |
| FI-05 | `artifact_storage_failure` | `StorageUnavailableError` during `PersistArtifactToS3` | `Catch` runs `CompensateAndFail` -> `FAILED`; `/resume` recovers S3 commit | Pre-state `FAILED` (`compensation_executed=true`); post-`/resume` `exec-d9e140eac9` `COMPLETED` + S3 KMS URI | **PASSED** |
| FI-06 | `denied_access` | `unauthorized-caller` / `AccessDeniedError` | Fail-closed with `0` retries (`ACCESS_DENIED`), zero S3 objects | Local & AWS SFN `FAILED` (`ACCESS_DENIED`), tokens redacted | **PASSED** |
| FI-07 | Test-config fault gate violation | Fault requested when `ALLOW_FAULT_INJECTION=false` / `PLATFORM_ENV=prod` | Rejected fail-closed before execution (`403 FAULT_INJECTION_DISABLED`) | Verified HTTP `403 FAULT_INJECTION_DISABLED` | **PASSED** |
| FI-08 | Route 53 Private DNS Failover | `eaipe-p16-resilience-primary-health-alarm-sandbox` -> `ALARM` | Health check (`6` observations) fails over `api.eaipe-p16.internal` `10.16.1.14` -> `10.17.1.155` | Secondary stack (`exec-717bbe5dfd`) `SUCCEEDED`; **within 61.26s probe window DNS stayed `10.16.1.14`** (alarm/resolver propagation > 61s) | **PARTIAL** |
| FI-09 | AWS FIS VPCE & Subnet S3 Chaos | `EXTmbbbkBiRyVF6` (`disrupt-vpc-endpoint`) & `EXT2cMYUvmRRgbr8` (`disrupt-connectivity` `s3`) | Sandbox-tagged targets impaired, halted via `fis_stop_alarm`, rerun cleanly as new ID | `EXPYuPBAjLjTmqnQMx`, `EXPrqoMcjDNkwoq46N` (rerun), `EXP25aPAMXCbSkVRTMt` ran & stopped on alarm (`4` log streams); **4s probe window did not observe packet drop** | **PARTIAL** |
| FI-10 | AI Cascade: `claude` vs. `ollama` (`llama3.2-sdlc:8k`) | `clear` + `vague` SDLC cases, unavailable port (`19999`), malformed JSON, downstream exhaustion | Raw triage invariants evaluated honestly (`provider_ready`), fallback routes to Claude (`>=45s`), malformed & downstream fail safely | Fault modes passed (fallback `exec-ae8260d996` `COMPLETED`, malformed `FAILED`, downstream `DOWNSTREAM_FAILED`); `claude` passed raw `clear` & hit 1 raw cycle violation on `vague`; **Ollama failed raw checks on both (`MISSING_ISSUE: SHOP-1`/`OPS-4`, `INVALID_RANKS`, `READINESS_VIOLATION`) -> `provider_ready=false`** | **MIXED (`Ollama NOT READY`)** |

## Open Items Remaining (Carried to `PRR-01`)

- **Ollama Raw Triage Non-Compliance:** Local `llama3.2-sdlc:8k` still fails raw Triage invariants on both synthetic cases and cannot be certified `provider_ready` without deterministic `ordering.py` post-processing.
- **Route 53 Changeover & FIS Data-Plane Windows:** Extending post-`ALARM` DNS polling (`> 180s`) and pre-stop FIS active fault windows (`> 30s`) is required to capture full IP switchover (`10.16.1.14 -> 10.17.1.155`) and live socket/S3 timeouts before production promotion.

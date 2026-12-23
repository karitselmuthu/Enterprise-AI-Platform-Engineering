# Failure Analysis — 16-e2e-failure-resilience

Record fault-injection experiments, observed failure behavior, blast radius, and corrective actions.

## Scenario Log (Local + Live Multi-Region AWS Sandbox)

| ID | Fault Scenario | Trigger | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| FI-01 | `transient_task_error` | `fail_attempts=1` (`<= max_retries=2`) | Step Functions `Retry` recovers cleanly | Local & AWS SFN `SUCCEEDED` (`attempts=2`, S3 `aws:kms`) | **PASSED** |
| FI-02 | `exhausted_retries` | Persistent `TransientTaskError` across 3 tries | Stops at `3` attempts -> `FAILED` (`RETRIES_EXHAUSTED`) | Local & AWS SFN `FAILED` (`RETRIES_EXHAUSTED`), `artifact_written=false` | **PASSED** |
| FI-03 | `duplicate_request` | Identical `idempotency_key` re-submitted | Zero duplicate side effects; altered payload `409` | Local & AWS `200` `idempotent_replay=true`, `side_effect_count=1`; conflict `409` | **PASSED** |
| FI-04 | `interrupted_execution` | `InterruptedExecutionError` post-checkpoint | Halts at `INTERRUPTED`; `/resume` commits S3 | Pre `INTERRUPTED`; post-`/resume` `COMPLETED` (`side_effect_count=1`) | **PASSED** |
| FI-05 | `artifact_storage_failure` | `StorageUnavailableError` during S3 commit | `Catch` runs `CompensateAndFail`; `/resume` recovers | Pre `FAILED` (`compensation_executed=true`); post-`/resume` `exec-5efa90be8d` `COMPLETED` | **PASSED** |
| FI-06 | `denied_access` | `unauthorized-caller` / `AccessDeniedError` | Fail-closed with `0` retries (`ACCESS_DENIED`) | Local & AWS SFN `FAILED` (`ACCESS_DENIED`), secrets redacted | **PASSED** |
| FI-07 | Fault gate violation | Fault when `ALLOW_FAULT_INJECTION=false` / `prod` | Rejected fail-closed (`403 FAULT_INJECTION_DISABLED`) | Verified HTTP `403 FAULT_INJECTION_DISABLED` | **PASSED** |
| FI-08 | **Route 53 Private DNS (5 States)** | `put_metric_data` (`PrimaryEndpointUnhealthy`/`SecondaryEndpointUnhealthy` = `1.0` -> `0.0`) | Healthy (`10.16.1.x`) -> Failover (`10.17.1.x`) -> Both Unhealthy (`PRIMARY` record) -> Failback (`10.16.1.x`) | Failover to `10.17.1.251` in **`83.72s`** (`exec-c2d2e18983` `SUCCEEDED`); Both `ALARM` returned `PRIMARY` `10.16.1.115`; Failback to `10.16.1.115` in **`0.32s`** (`6` HC checkers each) | **PASSED** |
| FI-09 | **AWS FIS Chaos & Alarm Halt** | `EXT97HiJDGNb9AWgp` (`disrupt-vpc-endpoint`) & `EXT3P9335qfF9g2v4` (`disrupt-connectivity` `s3`), `25s` hold | Real data-plane impairment, automatic halt via `fis_stop_alarm`, fresh rerun, recovery | `EXPro8YKgBdeRcxVvA` dropped VPCE TCP `443` (`tcp_443_reachable=false`) -> halted -> recovered `true`; `EXPGbXTmBbykopfZcv` reran cleanly; `EXPhik7UB5qFqFPB4W` caused `15.00s` Lambda S3 timeout -> recovered `true` | **PASSED** |
| FI-10 | **AI Cascade (`bedrock` / `claude` / `ollama`)** | `clear`/`vague` SDLC cases + unreachable port `19999`, malformed JSON, downstream exhaustion | Evaluates raw invariants honestly (including cycle `'Needs detail first'` prompt rule) + safe fallback & downstream isolation | Local & mock fault modes passed; `claude` CLI passed `clear` pre-prompt-fix & hit 1 raw cycle rule on `vague`; live `ollama` failed raw checks (now local dev only); live Bedrock `global.anthropic.claude-sonnet-4-6` returned `ResourceNotFoundException` (Anthropic use-case form not yet submitted on account) | **OPEN (Account Bedrock Form Pending)** |

## Remaining Production Blockers (Carried in `PRR-01`, `PRR-02` & Phase 07)

- **Bedrock Triage Validation (`PRR-01`):** Production triage uses Claude on Bedrock (`global.anthropic.claude-sonnet-4-6`, synthetic data only) with code-enforced ordering (`enforce_triage_rules`); Ollama is supported for local development only and is not a production dependency. Blocked on submitting the Anthropic Bedrock use-case form for the AWS account before re-running live `clear` and `vague` cases.
- **Lambda Account Quota (`PRR-02`):** `L-B99A9384` cap (`10.0`) requires AWS Support quota increase above the unreserved floor (`>= 17`) before enabling `reserved_concurrent_executions >= 2` in live deployments.
- **Phase 07 Live OpenSearch:** Contract tests pass with mocked SigV4 transport; live OpenSearch deployment awaits post-sandbox budget allocation beyond `$15/mo`.

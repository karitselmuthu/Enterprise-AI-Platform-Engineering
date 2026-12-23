# Recovery Runbook — End-to-End Failure and Resilience Validation

> **Question answered:** How do we restore normal operations?

## 1. Interrupted Execution Recovery (`INTERRUPTED`)
1. Inspect execution record and checkpoint via `GET /resilience/executions/{execution_id}` (verifies `checkpoint.task_completed == true`, `checkpoint.build_id`, and `side_effect_count == 1`).
2. Confirm underlying worker health via `GET /health` and `/ready`.
3. Trigger `POST /resilience/executions/{execution_id}/resume` with `{"clear_faults": true}`.
4. Verify final state reaches `COMPLETED` with `resumed_from_checkpoint == true`, `artifact_written == true`, and `side_effect_count` still `1`.

## 2. S3 Artifact Storage Failure Recovery (`ARTIFACT_STORAGE_FAILURE`)
1. Confirm S3 reachability / clear test-only storage fault (`POST /resilience/faults/toggle` -> `{"target": "s3", "fault_active": false}`).
2. Verify execution is `FAILED` with `reason_code == "ARTIFACT_STORAGE_FAILURE"` and `compensation_executed == true` (`checkpoint.task_completed == true`).
3. Call `POST /resilience/executions/{execution_id}/resume` (`clear_faults: true`) to persist the S3 manifest without re-executing `ExecutePipelineTask`.

## 3. Exhausted Retries & Denied Access (`RETRIES_EXHAUSTED` / `ACCESS_DENIED`)
- **Retries Exhausted (`RETRIES_EXHAUSTED`):** Terminal `FAILED` state cannot be resumed directly (`409 NON_RECOVERABLE_STATE`); remediate root cause and re-submit with a fresh `idempotency_key`.
- **Denied Access (`ACCESS_DENIED`):** Terminal fail-closed state with `attempts == 1` and zero S3 artifacts; grant valid caller IAM credentials/role before resubmitting.

## 4. AWS FIS Experiment Halts & Emergency Stop Recovery
1. Trigger or verify emergency stop alarm `eaipe-p16-resilience-fis-stop-alarm-sandbox` enters `ALARM` (halts all running FIS chaos actions immediately).
2. Stopped FIS experiments cannot be resumed; confirm system recovery (`vpc_dns_probe` TCP 443 and S3 reachability), return `fis_stop_alarm` to `OK`, and launch a new experiment ID if re-testing is required.

## 5. Multi-Region Sandbox Cleanup Verification (`ap-south-1` + `ap-southeast-1`)
```bash
terraform -chdir=phases/16-e2e-failure-resilience/infrastructure/aws-sandbox destroy -auto-approve
# Verify zero active VPCs, VPCEs, Lambdas, DDB tables, APIs, SFN state machines, PHZs, or FIS templates
```
*(VPC-attached Lambda ENIs can take ~21–23 minutes to release before security groups and subnets finish destroying; customer-managed KMS keys stay in `PendingDeletion` for their 7-day waiting period.)*

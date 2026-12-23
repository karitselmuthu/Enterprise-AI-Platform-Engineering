# Failover Strategy — End-to-End Failure and Resilience Validation

> **Question answered:** What happens when a dependency fails?

1. **Compute / Task Transient Failure:** Handled in-workflow by Step Functions `Retry` (`TransientTaskError`, `IntervalSeconds=1`, `MaxAttempts=2`, `BackoffRate=2.0`). Exhaustion falls through `Catch` to `HandleRetriesExhausted` -> `CompensateAndFail` -> DynamoDB `FAILED` (`RETRIES_EXHAUSTED`).
2. **S3 Artifact Storage Failure:** Handled by `PersistArtifactToS3` `Catch` -> `CompensateAndFail`, leaving `compensation_executed=True`, `artifact_written=False`, and task checkpoint intact in DynamoDB for subsequent `/resume`.
3. **Process / Execution Interruption:** Preserved explicitly as `INTERRUPTED` via `HandleInterrupted` (`record_interrupted`) rather than losing state or re-running side effects blindly.
4. **IAM / Access Denial (`AccessDeniedError`):** Treated as strictly non-retryable (`Catch` before general fallback) to fail closed immediately with `ACCESS_DENIED`.
5. **Regional Failover & Route 53 Private Hosted Zone (`ap-south-1 -> ap-southeast-1`):** `api.eaipe-p16.internal` resolves to the `ap-south-1` VPCE (`PRIMARY`) while healthy and fails over to the `ap-southeast-1` stack (`SECONDARY`) when the `CLOUDWATCH_METRIC` health check breaches `ALARM` (requiring `>60s` for alarm evaluation and VPC resolver propagation).
6. **AWS FIS Safety & Stop Guard:** Active FIS fault injection experiments abort automatically when `fis_stop_alarm` enters `ALARM`; stopped experiments cannot be resumed and must be launched as a fresh experiment after verifying target health.
7. **AI Provider Outage & Malformed Output Cascade:** Unavailable or timed-out primary providers (e.g., Ollama connection refused) fail over cleanly to `fallback_provider` (`claude`) with bounded `>=45s` timeout when configured, or fail closed (`PROVIDER_UNAVAILABLE` / `MALFORMED_MODEL_RESPONSE`) before triggering downstream Step Functions workflows.

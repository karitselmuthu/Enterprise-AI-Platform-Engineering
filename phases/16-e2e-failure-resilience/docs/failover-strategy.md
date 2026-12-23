# Failover Strategy — End-to-End Failure and Resilience Validation

> **Question answered:** What happens when a dependency fails?

1. **Compute / Task Transient Failure:** Handled in-workflow by Step Functions `Retry` (`TransientTaskError`, `IntervalSeconds=1`, `MaxAttempts=2`, `BackoffRate=2.0`). Exhaustion falls through `Catch` to `HandleRetriesExhausted` -> `CompensateAndFail` -> DynamoDB `FAILED` (`RETRIES_EXHAUSTED`).
2. **S3 Artifact Storage Failure:** Handled by `PersistArtifactToS3` `Catch` -> `CompensateAndFail`, leaving `compensation_executed=True`, `artifact_written=False`, and task checkpoint intact in DynamoDB for subsequent `/resume`.
3. **Process / Execution Interruption:** Preserved explicitly as `INTERRUPTED` via `HandleInterrupted` (`record_interrupted`) rather than losing state or re-running side effects blindly.
4. **IAM / Access Denial (`AccessDeniedError`):** Treated as strictly non-retryable (`Catch` before general fallback) to fail closed immediately with `ACCESS_DENIED`.
5. **DynamoDB Lock Outage:** Surfaced immediately at ingress (`503 DYNAMODB_UNAVAILABLE`) so un-tracked executions never bypass idempotency protection.

# Lessons Learned — End-to-End Failure and Resilience Validation

> **Question answered:** What did practical implementation teach us?

1. **AWS Sandbox Account Lambda Concurrency Floor (`10`):** Setting `reserved_concurrent_executions = 5` in a new AWS account with a default total concurrency quota of `10` fails with `InvalidParameterValueException` because AWS requires leaving at least `10` unreserved concurrent executions. Cost/blast control instead relies on IAM scoping, `timeout = 30`, SQS DLQ, and immediate teardown.
2. **Idempotency Requires Both Atomic Lock & Payload Hash:** Checking only key existence treats mutated retry payloads as safe replays. Storing `payload_sha256` alongside DynamoDB `attribute_not_exists(idempotency_key)` guarantees `200` replay for identical retries and `409 IDEMPOTENCY_CONFLICT` when payloads drift.
3. **Checkpoint Must Persist Before External Artifact Commit:** Persisting `checkpoint.task_completed` and `build_id` to DynamoDB right after `ExecutePipelineTask` allows both `INTERRUPTED` runs and `ARTIFACT_STORAGE_FAILURE` compensated runs to resume cleanly at `PersistArtifactToS3` (`side_effect_count == 1`).
4. **Shift-Left Secret & Checkov Hygiene Catches Fixture Strings:** Descriptive values containing key-like prefixes (e.g., `idem-...`) can trigger `gitleaks` `generic-api-key` rules, while explicit CloudWatch retention (`365` days), `AWS_IAM` API Gateway routes, SQS DLQs, and CMK encryption bring `checkov` to `88/88` passing before `terraform apply`.
5. **AWS Login Credential Provider in Scripts:** `boto3` scripts using native `aws login` sessions require `botocore[crt]` (`awscrt`); running verification via `uv run --with "botocore[crt]"` keeps `pyproject.toml` untouched while verifying live SigV4 calls cleanly.

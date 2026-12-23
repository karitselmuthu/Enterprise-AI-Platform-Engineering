# Design Decisions — End-to-End Failure and Resilience Validation

> **Question answered:** Why was this service selected?

## Key Decisions

1. **DynamoDB Conditional Lock (`attribute_not_exists(idempotency_key)`) + Canonical Payload Hash:** Prevents duplicate business outcomes on HTTP/client retries while catching mismatched payloads with `409 IDEMPOTENCY_CONFLICT`.
2. **Step Functions Standard Workflow ASL (`workflows/resilience-workflow.asl.json`):** Declarative `Retry` and `Catch` policies isolate backoff/retry mechanics from business Lambda code and produce verifiable execution history in CloudWatch and AWS Step Functions.
3. **Test-Config-Only Fault Gate (`ALLOW_FAULT_INJECTION`):** Prevents chaos/fault parameters from ever firing in default or production configurations (`403 FAULT_INJECTION_DISABLED`), avoiding any impact on shared Phases `01–15` resources.
4. **Checkpoint Before Side-Effecting S3 Commit:** Saving `checkpoint.task_completed = true` and `build_id` to DynamoDB right after `ExecutePipelineTask` allows interrupted or storage-failed runs to resume directly at `PersistArtifactToS3` (`side_effect_count == 1`).
5. **AWS Fault Injection Service (FIS) & Multi-Region DNS Failover Deferred:** Phase 16 validates application/orchestration-level resilience (`API Gateway -> Lambda -> Step Functions -> DynamoDB/S3 -> CloudWatch`). Multi-region Route53 DNS failover, FIS network blackholes, and live Ollama/AI_SDLC_Setup failures remain explicitly deferred.

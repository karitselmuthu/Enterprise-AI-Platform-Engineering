# Architecture — End-to-End Failure and Resilience Validation

> **Question answered:** How does this layer work?

![Phase 16 End-to-End Resilience Architecture](diagrams/resilience-architecture.svg)

*Source:* [resilience-architecture.html](diagrams/resilience-architecture.html)

## End-to-End Component Topology

1. **API Gateway HTTP API v2 / FastAPI Ingress (`:8016`):** Accepts `POST /resilience/execute`, `GET /resilience/executions/{execution_id}`, `POST /resilience/executions/{execution_id}/resume`, and `GET /health`, preserving `X-Correlation-ID`.
2. **Lambda Ingress & Fault Config Guard (`ALLOW_FAULT_INJECTION`):** Enforces that non-`"none"` fault scenarios are blocked (`403 FAULT_INJECTION_DISABLED`) outside explicitly enabled test configs or synthetic fixtures, then atomically claims `idempotency_key` in DynamoDB (`attribute_not_exists(idempotency_key)`).
3. **Step Functions State Machine (`workflows/resilience-workflow.asl.json`):** Executes `ValidateAndReserve -> ExecutePipelineTask -> PersistArtifactToS3 -> RecordFinalState` with bounded exponential `Retry` (`IntervalSeconds=1`, `MaxAttempts=2`, `BackoffRate=2.0` on `TransientTaskError`) and explicit `Catch` routes (`HandleAccessDenied`, `HandleInterrupted`, `HandleRetriesExhausted`, `CompensateAndFail`).
4. **DynamoDB State & Checkpoints:** Stores execution records, attempt logs, `side_effect_count`, payload SHA-256 digests (for `409 IDEMPOTENCY_CONFLICT`), and task checkpoints (`completed_steps`, `build_id`) with KMS encryption and PITR.
5. **S3 Artifact Store & CloudWatch Logs:** Writes immutable SHA-256 JSON manifests with 7-day temporary lifecycle cleanup (`ap-south-1` sandbox) and emits sanitized JSON execution/API/state logs to CloudWatch.

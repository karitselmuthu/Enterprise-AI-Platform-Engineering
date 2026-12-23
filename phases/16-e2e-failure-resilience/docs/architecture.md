# Architecture — End-to-End Failure and Resilience Validation

> **Question answered:** How does this layer work?

![Phase 16 End-to-End Resilience Architecture](diagrams/resilience-architecture.svg)

*Source:* [resilience-architecture.html](diagrams/resilience-architecture.html)

## End-to-End Component Topology

1. **API Gateway HTTP API v2 / FastAPI Ingress (`:8016`):** Accepts `POST /resilience/execute`, `GET /resilience/executions/{execution_id}`, `POST /resilience/executions/{execution_id}/resume`, `POST /resilience/ai-cascade`, and `GET /health`, preserving `X-Correlation-ID`.
2. **Lambda Ingress & Fault Config Guard (`ALLOW_FAULT_INJECTION`):** Enforces that non-`"none"` fault scenarios are blocked (`403 FAULT_INJECTION_DISABLED`) outside explicitly enabled test configs or synthetic fixtures, then atomically claims `idempotency_key` in DynamoDB (`attribute_not_exists(idempotency_key)`).
3. **Step Functions Standard Workflow (`workflows/resilience-workflow.asl.json`):** Executes `ValidateAndReserve -> ExecutePipelineTask -> PersistArtifactToS3 -> RecordFinalState` with bounded exponential `Retry` (`IntervalSeconds=1`, `MaxAttempts=2`, `BackoffRate=2.0` on `TransientTaskError`) and explicit `Catch` routes (`HandleAccessDenied`, `HandleInterrupted`, `HandleRetriesExhausted`, `CompensateAndFail`).
4. **Multi-Region Sandbox & Route 53 Private Hosted Zone (`ap-south-1` + `ap-southeast-1`):** Mirrors the full serverless stack in `ap-southeast-1` (`secondary.tf`) alongside isolated primary (`10.16.0.0/16`) and secondary (`10.17.0.0/16`) VPCs, PrivateLink `execute-api` Interface endpoints, an S3 Gateway endpoint, a Route 53 Private Hosted Zone (`eaipe-p16.internal`) with `PRIMARY`/`SECONDARY` failover records tied to a `CLOUDWATCH_METRIC` health check, and a VPC-attached DNS/endpoint probe Lambda (`src/handlers/vpc_dns_probe.py`).
5. **Controlled AWS FIS Experiments (`infrastructure/aws-sandbox/route53_fis.tf`):** Targets only sandbox-tagged resources (`FisTarget = "eaipe-p16-sandbox"`) via `aws:network:disrupt-vpc-endpoint` and `aws:network:disrupt-connectivity` (`scope = "s3"`), bounded by `PT2M` duration and an emergency CloudWatch Alarm stop condition (`fis_stop_alarm`).
6. **AI Cascade Harness (`src/application/ai_cascade.py`):** Evaluates Bedrock Claude (`INF_BEDROCK_REASONING_PRO_ID` defaulting to `global.anthropic.claude-sonnet-4-6`, synthetic data only for `global.*`), optional `claude` CLI, and local development-only `ollama` (`llama3.2-sdlc:8k`) against synthetic SDLC triage cases (`triage-prioritize-clear`, `triage-prioritize-vague`), separating raw model triage pass/fail (`provider_ready`) from code-owned deterministic ordering enforcement (`enforce_triage_rules`), plus provider timeout/unavailable fallback, malformed JSON handling, and downstream workflow failure propagation.

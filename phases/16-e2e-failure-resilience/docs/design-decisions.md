# Design Decisions — End-to-End Failure and Resilience Validation

> **Question answered:** Why was this service selected?

## Key Decisions

1. **DynamoDB Conditional Lock (`attribute_not_exists(idempotency_key)`) + Canonical Payload Hash:** Prevents duplicate business outcomes on HTTP/client retries while catching mismatched payloads with `409 IDEMPOTENCY_CONFLICT`.
2. **Step Functions Standard Workflow ASL (`workflows/resilience-workflow.asl.json`):** Declarative `Retry` and `Catch` policies isolate backoff/retry mechanics from business Lambda code and produce verifiable execution history in CloudWatch and AWS Step Functions.
3. **Test-Config-Only Fault Gate (`ALLOW_FAULT_INJECTION`):** Prevents chaos/fault parameters from ever firing in default or production configurations (`403 FAULT_INJECTION_DISABLED`), avoiding any impact on shared Phases `01–15` resources.
4. **Route 53 Private Hosted Zone (`eaipe-p16.internal`) + `CLOUDWATCH_METRIC` Health Check:** Enables multi-region failover testing between `ap-south-1` and `ap-southeast-1` private VPC endpoint IPs without registering or exposing a public domain, verified from inside the VPC by `vpc_dns_probe.py`.
5. **Infrastructure-Level FIS Network & VPCE Actions (`aws:network:disrupt-vpc-endpoint`, `aws:network:disrupt-connectivity`):** AWS FIS `aws:fis:inject-api-unavailable-error` rejects `s3`/`dynamodb`/`kms` namespaces (`ValidationException`) and only supports `aws:iam:role` via explicit `resource_arns`, while `aws:lambda:invocation-error` requires external Lambda extension layers. Network/VPCE FIS templates test genuine VPC chaos against sandbox-tagged targets (`FisTarget = "eaipe-p16-sandbox"`) without extra Lambda extensions, paired with a CloudWatch Alarm stop condition (`fis_stop_alarm`).
6. **Honest Raw vs. Enforced Triage Gate (`provider_ready`):** `AiCascadeRunner` keeps `raw_triage_passed` strictly separate from deterministic code enforcement (`enforce_triage_rules`), so failing models (such as `llama3.2-sdlc:8k` dropping `SHOP-1`/`OPS-4`) are never promoted as `provider_ready=true` until their raw triage output passes all invariants.

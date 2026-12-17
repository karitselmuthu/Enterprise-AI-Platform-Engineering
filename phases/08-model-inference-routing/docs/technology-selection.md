# Technology Selection & LocalStack Verification (Step 06) — Phase 08

| Capability | Local Python / Docker (`port 8008`) | LocalStack (`localstack:3.8`) | AWS Sandbox Target |
| :--- | :--- | :--- | :--- |
| **Model Inference** | Deterministic `MockModelProvider` (`fast-lite`, `balanced-std`, `reasoning-pro`) | **Not supported** (`bedrock-runtime` absent in OSS) | Amazon Bedrock (`InvokeModel` / `Converse`) |
| **Routing Policy Store** | `config/routing-policy.yaml` + SSM adapter hook | **Supported (`ssm`)** | AWS Systems Manager Parameter Store |
| **IAM & Permissions** | Python policy checks | **Supported (`iam`)** | Scoped `bedrock:InvokeModel` IAM role |
| **Telemetry & Usage** | Structured JSON logs (`redact_prompt_in_logs=true`) | **Supported (`logs`)** | Amazon CloudWatch Logs (`365d`) |

### Step 06 Conclusion
Because **LocalStack Community (`3.8`) does not emulate `bedrock` runtime inference** and real AWS credentials are excluded from automated unit/CI suites, local testing exercises full routing, latency/cost differentiation, timeout/throttle/malformed faults, budget caps, and fallback chains through `MockModelProvider`, while `BedrockProviderAdapter` encapsulates `boto3("bedrock-runtime")` cleanly for optional AWS Sandbox runs. LocalStack containers provision `ssm,logs,iam`.

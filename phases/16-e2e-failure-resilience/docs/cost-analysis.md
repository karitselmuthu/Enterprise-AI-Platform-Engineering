# Cost Analysis — End-to-End Failure and Resilience Validation

> **Question answered:** What is the operational cost?

| AWS Sandbox Service (`ap-south-1` + `ap-southeast-1`) | Usage Driver | Estimated Cost (Ephemeral QA Session) | Cleanup Control |
| :--- | :--- | :--- | :--- |
| **KMS CMKs (`2` regions)** | 1 key in `ap-south-1` + 1 key in `ap-southeast-1` | ~\$1.00/key/month prorated (~31 min active run < \$0.01; pending deletion free) | `terraform destroy` (`7d` deletion window) |
| **Interface VPC Endpoints (`2` `execute-api`) + S3 Gateway** | 2 interface ENIs across 2 regions during < 35m window | ~\$0.01/hr/endpoint -> < \$0.02 total for session | Destroyed immediately (`terraform destroy`) |
| **API Gateway v2, Lambda & Step Functions Standard** | Pay-per-request across 2 regions, DNS probe & FIS tests | < \$0.05 (Free Tier / ~15 invocations & state transitions) | Zero idle cost; destroyed immediately |
| **DynamoDB (`PAY_PER_REQUEST`) + S3 (`7d` TTL)** | On-demand RCU/WCU + KMS SSE manifests | < \$0.10 | `force_destroy = true` + 7d lifecycle |
| **Route 53 PHZ + CloudWatch Health Check + AWS FIS** | 1 PHZ (~$0.50/mo prorated) + 1 alarm check + 3 `PT2M` FIS runs (< $0.30) | < \$0.40 session charge | Destroyed immediately via Terraform |
| **Local AI Inference (`Claude CLI` + local `Ollama`)** | `claude -p` on-demand calls + local GPU `llama3.2-sdlc:8k` (`0` cloud GPU cost) | < \$0.50 API / \$0.00 Ollama | Bounded timeouts (`45s`) |
| **Total Estimated Burn** | Multi-region DR/FIS/AI QA + immediate teardown | **< \$2.00 session** (monthly cap alert at **\$15 USD**) | Verified `0` active resources (`93 destroyed`) |

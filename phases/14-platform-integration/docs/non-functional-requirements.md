# Step 04 — Non-Functional Requirements (`14-platform-integration`)

| ID | Category | Local Gate E Target | AWS Sandbox Distinction |
|---|---|---|---|
| `NFR-14-001` | End-to-End Latency | P95 full Gate E flow `< 250 ms` locally | Live Bedrock + multi-AZ hops measured separately in AWS Sandbox |
| `NFR-14-002` | Correlation Continuity | `100%` of spans, audits, responses & cost records carry matching `correlation_id` | X-Ray & CloudWatch Logs Insights query verification |
| `NFR-14-003` | Privacy & Security | `0` unredacted secrets, JWTs, or PII across logs, traces, or egress text | Bedrock Guardrails + KMS + GuardDuty Runtime Monitoring |
| `NFR-14-004` | Resource Budget | Orchestrator harness `< 512 MB` RAM / `0.75` CPU on 8 GB Mac | Fargate / Lambda scaling profiles in Terraform |
| `NFR-14-005` | Cost Attribution | `100%` of AI runs tagged (`tenant_id`, `workload`, `environment`) in FinOps | Verified against AWS Cost Explorer / Budgets alerts |

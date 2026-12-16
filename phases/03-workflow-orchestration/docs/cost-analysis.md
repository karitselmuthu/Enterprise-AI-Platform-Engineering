# Cost Analysis — Phase 03 (Workflow Orchestration)

| Deployment Mode | Resource Profile | Estimated Operational Cost | Notes |
| :--- | :--- | :--- | :--- |
| Local Python (`uvicorn`) | Minimal host Python process (`< 100 MB` RAM) | \$0 | Fastest dev/test loop on 8 GB Mac |
| Docker / Colima (`docker-compose.yaml`) | `256m` RAM, `0.5` CPU cap | \$0 | Verifies non-root container & `HEALTHCHECK` |
| LocalStack (`stepfunctions,lambda,logs,iam`) | `1024m` RAM cap | \$0 | Validates ASL state machine & CloudWatch log delivery |
| AWS Step Functions (Standard Workflow) | ~6 state transitions per 5-step run (`\$0.025` per 1,000 transitions after 4,000 free/month) | ~\$0.00015 / workflow | High durability & audit trail; use Express Workflows for ultra-high-rate (< 5 min) flows |

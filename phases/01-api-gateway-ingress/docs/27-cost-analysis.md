# 27 — Cost Analysis

> **Phase:** `01-api-gateway-ingress`

## Local Resource Footprint (8 GB RAM Mac)

- **Local Python (`uvicorn`):** ~45–75 MB RSS during automated tests.
- **Docker Container (`docker-compose.yaml`):** Capped at `256 MB` RAM / `0.5 CPU`.
- **LocalStack (scoped `apigateway,lambda,iam,logs`):** Capped at `1024 MB` RAM.

## Estimated AWS Sandbox Cost (100k Requests / Month Baseline)

| AWS Service | Pricing Basis (`us-east-1` ballpark) | Estimated Monthly Cost |
| :--- | :--- | :---: |
| **Amazon API Gateway (HTTP API)** | ~\$1.00 per million requests | ~\$0.10 |
| **AWS Lambda (Ingress Proxy)** | 100k invocations × 128 MB × ~20 ms (within Free Tier / minimal) | ~\$0.00 – \$0.05 |
| **Amazon Cognito** | Standard MAU free tier up to 50k MAUs | \$0.00 |
| **CloudWatch Logs** | ~0.2 GB ingested (`7-day` retention) | ~\$0.10 |
| **Total Estimated Baseline** | | **< \$0.50 / month** (sandbox) |

*Note: Always run `./scripts/destroy.sh` after AWS Sandbox validation to avoid lingering resources.*

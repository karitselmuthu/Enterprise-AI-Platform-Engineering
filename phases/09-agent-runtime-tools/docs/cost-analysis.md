# Cost Analysis — Phase 09

## Local Footprint (8 GB RAM Mac)
- **FastAPI container (`256m`, `0.5` vCPU):** Synthetic tools and in-memory agent checkpoints add `< 20 MB` overhead; omitting heavy Step Functions & OpenSearch containers keeps RAM well inside the 8 GB ceiling.
- **LocalStack (`dynamodb,logs,lambda,iam`):** Capped at `1024m` when invoked.

## AWS Equivalent & FinOps Impact
- **Iteration & Duplicate-Call Caps (`max_steps=6`, `max_duplicate_tool_calls=2`):** Prevent unbounded planner reasoning loops that multiply Bedrock token spend and Lambda invocation counts on stuck tasks.
- **AWS Lambda + DynamoDB (`PAY_PER_REQUEST`):** Sub-dollar cost at sandbox/verification traffic levels (`lambda` free tier + per-request DynamoDB writes).

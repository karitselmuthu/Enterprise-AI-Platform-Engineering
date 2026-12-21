# Step 02 — Learning Objectives (`14-platform-integration`)

What platform composition teaches beyond standalone single-phase testing:

- **Contract Compatibility Across Boundaries:** Verify that request envelopes, `X-Correlation-ID` headers, error codes (`401`, `403`, `422`, `503`), and state versions propagate cleanly without schema translation mismatches.
- **No Business Logic Duplication:** Compose existing `01`–`13` modules behind isolated imports (`phase_loader`) rather than copying logic into an integration monolith.
- **Environment & Mock Boundary Discipline:** Distinguish deterministic in-process execution + LocalStack `3.8` (`apigateway,lambda,stepfunctions,dynamodb,sqs,s3,logs`) from managed AWS Sandbox verification (`Bedrock`, `Cognito`, `OpenSearch`, `ElastiCache`, `GuardDuty`, `Cost Explorer`).
- **End-to-End Lifecycle & Teardown:** Initialize and tear down `13` FastAPI containers cleanly across every Gate E run with zero residual disk or port leaks on an `8 GB` Mac.

# Step 03 — Functional Requirements (`13-finops`)

| ID | Requirement | Validation |
|---|---|---|
| `FR-13-001` | Calculate USD cost per request from token & compute usage rates | Unit & integration tests |
| `FR-13-002` | Enforce mandatory allocation tags (`tenant_id`, `workload`, `environment`) | Negative & failure-injection tests |
| `FR-13-003` | Aggregate spend per tenant & per model (`GET /finops/summary`) | Integration & unit tests |
| `FR-13-004` | Evaluate budgets with `WARNING` (>= 80%) and `EXCEEDED` (> 100%) alerts plus optimization tips | Unit & integration tests |
| `FR-13-005` | Reject unknown models / malformed negative rates cleanly & fail controlled on service outage (`503`) | Failure-injection & recovery tests |

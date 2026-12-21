# Step 15 — Lessons Learned (`13-finops`)

1. **Enforce Mandatory Allocation Tags at Ingestion:** Rejecting records missing `tenant_id`, `workload`, or `environment` keeps tenant attribution at `100%` without orphan spend cleanup scripts.
2. **Proactive 80% Budget Warnings Beat Hard Caps:** Emitting model downgrade tips (`reasoning-pro -> balanced-std`) at `80%` utilization lets workloads self-correct before hitting `100%`.
3. **Separate Synthetic Rate Validation from AWS Billing APIs:** Synthetic rate cards validate deterministic unit economics locally even though LocalStack OSS does not emulate live Cost Explorer/AWS Budgets billing engines.

# Failover Strategy — Enterprise Architecture and Production-Readiness Review

> **Question answered:** What happens when a dependency fails?

1. **CloudWatch Logs / Metric Outage:** `evaluate()` fails closed (`503 GOVERNANCE_DEPENDENCY_UNAVAILABLE`) rather than emitting un-audited readiness approvals.
2. **AWS Budgets Query Failure / Over-Budget:** Fails closed (`503` on backend failure; `BLOCKED` verdict when requested monthly budget exceeds the `USD 15` cap).
3. **IAM Permission Denial:** Returns `403 IAM_ACCESS_DENIED` immediately with zero secret leakage in audit logs.
4. **Unclean Sandbox Detection:** Fails readiness verification (`cleanup_verified=false`, `BLOCKED`) until `destroy.sh` / `terraform destroy` clears orphaned resources and re-evaluation passes.

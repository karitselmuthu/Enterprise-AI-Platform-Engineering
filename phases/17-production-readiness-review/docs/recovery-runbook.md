# Recovery Runbook — Enterprise Architecture and Production-Readiness Review

> **Question answered:** How do we restore normal operations?

1. **Blocked Review Due to Uncleaned Sandbox (`cleanup_verified == false`):** Run `terraform destroy -auto-approve` in active `infrastructure/aws-sandbox/` folders and verify `aws resourcegroupstaggingapi get-resources`, then re-run `POST /prr/evaluate`.
2. **Blocked Production Review (`PRR-01` / `PRR-05`):** Submit the Anthropic Bedrock use-case details form on the AWS account and verify live Bedrock Claude triage (`global.anthropic.claude-sonnet-4-6`, synthetic data only) plus live Bedrock/OpenSearch golden evaluations (`PRR-05`), then close or waive those risks via formal Change Advisory Board review (`allow_critical_override=true` when waiving).
3. **CloudWatch / Budgets Transient Outage:** Restore AWS telemetry access (clear test-only faults via `POST /prr/faults/toggle` with `fault_active=false`) and re-run evaluation + sign-off.
4. **Sandbox Teardown (`ap-south-1`):**
   ```bash
   terraform -chdir=phases/17-production-readiness-review/infrastructure/aws-sandbox destroy -auto-approve
   ```

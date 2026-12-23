# Recovery Runbook — Enterprise Architecture and Production-Readiness Review

> **Question answered:** How do we restore normal operations?

1. **Blocked Review Due to Uncleaned Sandbox (`cleanup_verified == false`):** Run `terraform destroy -auto-approve` in active `infrastructure/aws-sandbox/` folders and verify `aws resourcegroupstaggingapi get-resources`, then re-run `POST /prr/evaluate`.
2. **Blocked Production Review (`PRR-01`):** Execute multi-region Route53 DNS failover drills, AWS FIS chaos experiments, and live `AI_SDLC_Setup` + Ollama cascade tests, then transition `PRR-01` to mitigated/waived via formal Change Advisory Board review.
3. **CloudWatch / Budgets Transient Outage:** Restore AWS telemetry access (clear test-only faults via `POST /prr/faults/toggle` with `fault_active=false`) and re-run evaluation + sign-off.
4. **Sandbox Teardown (`ap-south-1`):**
   ```bash
   terraform -chdir=phases/17-production-readiness-review/infrastructure/aws-sandbox destroy -auto-approve
   ```

# Platform Alert Coverage Matrix (`11-observability-agentops`)

Maps platform operational signals, thresholds, owning phases, Terraform CloudWatch alarm status, and recovery runbooks across Phases `01–13`.

| Signal / Metric | Owning Phase | Threshold / Trigger Condition | TF Alarm Status (`main.tf`) | Linked Recovery Runbook |
| :--- | :---: | :--- | :--- | :--- |
| `EvalRegressions` (AI output quality drop) | `11` | `>= 1` within `60s` (`eval_score < 0.75`) | **Implemented** (`eval_regression_alarm`) | [13-recovery-runbook.md](13-recovery-runbook.md) |
| `TenantBudgetUtilizationPct` (spend warning / cap) | `13` | `>= 80%` (`WARNING`) / `> 100%` (`EXCEEDED`) | **Implemented** (`budget_warning_alarm` + `monthly_ai_cap`) | [Phase 13 Runbook](../../13-finops/docs/13-recovery-runbook.md) |
| Ingress `5XX` / JWT Validation Surge | `01` | `> 2%` 5XX rate over `60s` | Planned (AWS Sandbox) | [Phase 01 Runbook](../../01-api-gateway-ingress/docs/22-recovery-runbook.md) |
| Container Unhealthy / RSS Memory Limit | `02` | Readiness probe failure (`>= 2` consecutive) | Planned (AWS Sandbox) | [Phase 02 Runbook](../../02-compute-runtime/docs/recovery-runbook.md) |
| Workflow Timeouts / Exhausted Retries | `03` | `TIMED_OUT` or `FAILED` state count `>= 3` | Planned (AWS Sandbox) | [Phase 03 Runbook](../../03-workflow-orchestration/docs/recovery-runbook.md) |
| DLQ Visible Messages (`>= 1`) | `05` | `ApproximateNumberOfMessagesVisible >= 1` | Planned (AWS Sandbox) | [Phase 05 Runbook](../../05-messaging-events/docs/recovery-runbook.md) |
| Cache Hit Ratio Drop / Origin Timeout | `06` | Hit rate `< 50%` over `300s` | Planned (AWS Sandbox) | [Phase 06 Runbook](../../06-caching-performance/docs/recovery-runbook.md) |
| Inference `429` / `PROVIDER_UNAVAILABLE` (`503`) | `08` | Fallback exhaustion rate `> 0` | Planned (AWS Sandbox) | [Phase 08 Runbook](../../08-model-inference-routing/docs/recovery-runbook.md) |
| Policy / Secrets Outage (`503`) | `10` | `policy_outage` or `secrets_outage` active | Planned (AWS Sandbox) | [Phase 10 Runbook](../../10-security-governance/docs/13-recovery-runbook.md) |
| Primary Region Failover (`us-east-1 -> us-west-2`) | `12` | `failover_threshold = 2` unhealthy Route53 checks | **Route53 Health Check Declared** (Alarm planned for AWS) | [Phase 12 Runbook](../../12-reliability-disaster-recovery/docs/14-recovery-runbook.md) |

> **Scope Note:** Additional `aws_cloudwatch_metric_alarm` Terraform declarations should be added incrementally as live CloudWatch metric streams are exercised during AWS Sandbox validation (Phases `14`/`16`).

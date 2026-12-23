# Phase 17 — Separate AWS Sandbox Verification (`ap-south-1`)

> **Scope:** CloudWatch (`dashboard`, `metric_alarm`, `PutMetricData`), IAM (`eaipe-p17-prr-auditor-sandbox`), CloudWatch Logs (`/aws/eaipe/eaipe-p17-prr-sandbox` KMS-encrypted, `365d`), and AWS Budgets (`USD 15` alert) in `ap-south-1`.

## Controlled AWS Sandbox Execution Record (`ap-south-1`, Account `902510603662`)

- **Deploy & Teardown:** `terraform apply` provisioned **`9 added`** resources cleanly; after verification, `terraform destroy` removed all **`9 destroyed`** active resources (KMS CMK scheduled in AWS 7-day `PendingDeletion`).
- **IAM Control:** Verified role `eaipe-p17-prr-auditor-sandbox` and inline scoped policy `eaipe-p17-prr-auditor-policy-sandbox`.
- **CloudWatch & Logs:** Verified dashboard `eaipe-p17-prr-dashboard-sandbox`, alarm `eaipe-p17-prr-blocked-alarm-sandbox` (`INSUFFICIENT_DATA` prior to evaluation window), `PutMetricData` (`EAIPE/PRR`), and `CreateLogStream`/`PutLogEvents` write to KMS-encrypted `/aws/eaipe/eaipe-p17-prr-sandbox` (`put_log_events` succeeded; immediate readback observed eventual-consistency `0` before delayed propagation).
- **AWS Budget:** Confirmed `eaipe-p17-prr-monthly-alert-sandbox` capped at `15.0 USD`.

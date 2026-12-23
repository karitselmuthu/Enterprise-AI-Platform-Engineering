# Design Decisions — Enterprise Architecture and Production-Readiness Review

> **Question answered:** Why was this service selected?

1. **Fail-Closed PRR Gate (`CONDITIONAL_APPROVAL` vs `BLOCKED`):** Sandbox/staging releases with verified controls and explicitly tracked deferrals (`PRR-01..03`) receive `CONDITIONAL_APPROVAL`; production targets with unmitigated multi-region/FIS deferrals, DevSecOps findings, or uncleaned sandboxes fail closed (`BLOCKED`).
2. **Read-Only Live Monorepo Inventory:** Inspecting `phases/01–16` on disk dynamically catches missing runbooks, assessments, or Dockerfiles instead of relying on static booleans.
3. **CloudWatch Dashboard + Metric Alarm (`ReadinessBlockedCount`):** Centralizes blocking PRR events alongside `$15 USD` budget alerts and CMK-encrypted audit logs (`365d` retention).
4. **Scoped Least-Privilege IAM Auditor Role:** Restricts telemetry publishing (`cloudwatch:PutMetricData` conditioned on `cloudwatch:namespace = EAIPE/PRR`), log writes, and budget inspection cleanly.

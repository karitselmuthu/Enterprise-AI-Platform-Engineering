# Failover Strategy — AI SDLC Platform Integration (`15-ai-sdlc-integration`)

> **Question answered:** What happens when build, storage, IAM, evaluation, promotion, or platform layers fail?

| Fault Target | Trigger / Simulation | Controlled Behavior | Outcome State |
| :--- | :--- | :--- | :--- |
| **CodeBuild / Builder Timeout** | `simulate_build_timeout=true` or `"codebuild"` toggle | Aborts before artifact storage (`BUILD_TIMEOUT`), logs `run_id`, preserves `active_version` | `state="failed"`, `build_status="TIMED_OUT"` |
| **S3 Storage Unavailable** | `simulate_storage_unavailable=true` or `"s3"` toggle | Stops at storage step (`STORAGE_UNAVAILABLE`) before evaluation or promotion | `state="failed"`, `reason_code="STORAGE_UNAVAILABLE"` |
| **IAM / S3 Access Denied** | `simulate_access_denied=true` or `"iam"` toggle | Fails closed (`ACCESS_DENIED`), records denied `run_id` and `correlation_id` in operational logs | `state="failed"`, `reason_code="ACCESS_DENIED"` |
| **Promotion Failure** | `simulate_promotion_failure=true` | Automatically invokes `RollbackManager`, restoring `active_version` to previous known-good candidate | `state="rolled_back"`, `promotion_decision="ROLLED_BACK"` |
| **Rollback Failure** | `simulate_rollback_failure=true` or no prior version | Raises `RollbackFailedError` -> HTTP `422 ROLLBACK_FAILED` without silently claiming recovery | `422 ROLLBACK_FAILED` |
| **QA Eval / FinOps / DR Outage** | `"eval"`, `"08"`, `"10"`, `"11"`, `"12"` fault toggles | Eval/FinOps block release (`BLOCKED`); Phase `12` shifts `us-west-2` during exporter outage (`11`) | Controlled block or `dr_region="us-west-2"` |

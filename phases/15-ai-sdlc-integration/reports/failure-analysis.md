# Failure Analysis — `15-ai-sdlc-integration` (`Gate F`)

Record fault-injection and negative experiments across the platform-side candidate pipeline and closed-loop AI SDLC flow.

| ID | Fault / Negative Case | Expected Behavior | Observed Behavior | Status |
| :--- | :--- | :--- | :--- | :---: |
| **FI-15-01** | Build timeout (`simulate_build_timeout=true`) | Abort before S3 storage (`TIMED_OUT`, `BUILD_TIMEOUT`), preserve `active_version` | `state="failed"`, `build_status="TIMED_OUT"` | **PASSED** |
| **FI-15-02** | Unavailable S3 storage (`target_phase="s3"`) | Fail safely (`STORAGE_UNAVAILABLE`) prior to evaluation | `state="failed"`, `reason_code="STORAGE_UNAVAILABLE"` | **PASSED** |
| **FI-15-03** | Denied IAM / S3 access (`target_phase="iam"`) | Block execution (`ACCESS_DENIED`), log `run_id`, `candidate_id`, `correlation_id` | `state="failed"`, structured audit event verified | **PASSED** |
| **FI-15-04** | Malformed artifact / immutable checksum conflict | Reject payload (`MALFORMED_ARTIFACT` / `ImmutableArtifactError`) | Blocked cleanly before evaluation | **PASSED** |
| **FI-15-05** | Eval missing metric / malformed / below threshold | Block promotion (`409` on explicit promote) | `state="rejected"`, `promotion_decision="BLOCKED"` | **PASSED** |
| **FI-15-06** | Duplicate `candidate_id` or `idempotency_key` | Reject duplicate submission cleanly | HTTP `409 DUPLICATE_CANDIDATE` | **PASSED** |
| **FI-15-07** | Failed promotion (`simulate_promotion_failure=true`) & rollback failure | Promotion failure auto-reverts to prior known-good version; simulated rollback failure returns `422 ROLLBACK_FAILED` | Auto-rollback restored prior version; rollback fault surfaced `422` | **PASSED** |

# Lessons Learned — Phase 03 (Workflow Orchestration)

1. **Keeping ASL and Python Execution Aligned:** Defining `workflows/service-request.asl.json` as the single structural source of truth clarified retry vs. permanent-error vs. timeout routing before writing Python code.
2. **Checkpoint Invariants Prevent Duplicate Side Effects:** Tracking both `completed_steps` and `next_step_index` ensures interrupted/paused workflows resume strictly at the next step rather than re-running completed work or skipping validation.
3. **Swagger Ergonomics & Side-Effect Warnings:** Marking fault-injection (`/interrupt`) and state-mutating (`/cancel`, `/resume`) endpoints with explicit OpenAPI `summary` descriptions prevents confusing `409 INVALID_TRANSITION` responses during exploratory testing.
4. **Shift-Left Container & IaC Scanning:** Integrating `trivy config`, `checkov`, and `gitleaks` during development ensured non-root container `USER`, CloudWatch retention (`365` days), and least-privilege Step Functions IAM policies were built cleanly from the start.

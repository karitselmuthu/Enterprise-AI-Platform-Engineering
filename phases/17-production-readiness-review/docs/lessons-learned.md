# Lessons Learned — Enterprise Architecture and Production-Readiness Review

> **Question answered:** What did practical implementation teach us?

1. **Automated Monorepo Evidence Collection Exposes Documentation Drift:** Running `evidence_collector.py` against all 16 built phases immediately caught that Phases `10–13` used prose/table verdict markers (`Local Validated` / `PASSED`) rather than markdown checkboxes (`- [x]`), ensuring PRR handles heterogeneous assessment evidence accurately.
2. **Separating `CONDITIONAL_APPROVAL` from `BLOCKED` Prevents False Confidence:** Allowing `sandbox` sign-offs when `PRR-01..05` are tracked while hard-blocking `production` sign-offs preserves honesty about Bedrock account onboarding (`PRR-01`) and CI mock-model evaluation (`PRR-05`), while letting production approve cleanly once every blocking risk is closed or waived.
3. **Fail-Closed Governance Telemetry Avoids Silent Bypass:** Rejecting evaluations (`503`/`403`) whenever CloudWatch or Budgets checks fail guarantees readiness sign-offs never proceed without an audit trail.

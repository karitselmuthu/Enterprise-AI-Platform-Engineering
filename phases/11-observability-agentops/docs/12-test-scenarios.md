# Step 11 — Test Scenarios (`11-observability-agentops`)

- `fixtures/traces/sample-traces.json`: Normal, slow (> 1000ms), and denied trace spans.
- `fixtures/evaluations/eval-cases.json`: High-quality grounded pass (`prompt-v1.2`) and low-quality regression (`prompt-v1.1`).
- `fixtures/invalid/bad-evals.json`: Unregistered `prompt_version` (`prompt-v99.9`).
- `fixtures/synthetic/redaction-sample.json`: Sensitive header/PII attributes to verify redaction.

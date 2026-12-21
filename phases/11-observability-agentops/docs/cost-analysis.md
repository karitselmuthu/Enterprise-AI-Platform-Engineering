# Cost Analysis — Phase 11 (`11-observability-agentops`)

| Resource | Local Cost | Est. AWS Sandbox Monthly Baseline |
|---|---|---|
| CloudWatch Logs (`365d`, KMS CMK) | \$0.00 | ~\$1.50 (sandbox volume + CMK) |
| CloudWatch Metric Alarm (`EvalRegressions`) | \$0.00 | \$0.10 / alarm |
| AWS X-Ray Sampling (`10%` rate) | \$0.00 | < \$1.00 (free tier covers first 100k traces) |

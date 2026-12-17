# Known Limitations — Phase 08

1. **Mock completions locally:** Local and CI suites exercise `MockModelProvider` (`bedrock` runtime inference is absent from LocalStack OSS); real model inference requires AWS credentials in the AWS Sandbox using `BedrockProviderAdapter`.
2. **In-memory tenant spend tracker:** Cumulative tenant USD spend resets on process restart; durable billing ledgers belong to Phase 13 (`13-finops`) and Phase 04 state storage.
3. **Offline Semgrep rule fetch:** `semgrep` inside the offline terminal sandbox exits `2` (`WARN`); full `p/python` + `p/secrets` rules run in GitHub Actions CI.

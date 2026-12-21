# Step 15 — Lessons Learned

1. **Regex + Pattern Normalization Beats Naive Substring Checks:** Collapsing repeated whitespace and normalizing case catches trivial obfuscation without heavy NLP dependencies.
2. **Never Tie Credential Redaction to Optional PII Flags:** Disabling PII redaction for public summaries must never re-enable API key or secret token leakage.
3. **Avoid Hardcoded Dummy Secrets in Terraform & Fixtures:** Managing synthetic secret values outside Terraform HCL or via masked mock responses prevents accidental credential exposure and keeps `gitleaks` + `checkov` completely green (`29/29 passed`).
4. **Encrypt CloudWatch Log Groups with KMS CMK:** Binding `aws_cloudwatch_log_group.kms_key_id`, `aws_kms_key.enable_key_rotation = true`, and `aws_secretsmanager_secret.kms_key_id` satisfies Checkov and Trivy Misconfig with zero suppressions.

output "kms_key_arn" {
  value = aws_kms_key.security_cmk.arn
}

output "kms_alias_name" {
  value = aws_kms_alias.security_cmk_alias.name
}

output "secret_arn" {
  value = aws_secretsmanager_secret.service_token.arn
}

output "audit_log_group_name" {
  value = aws_cloudwatch_log_group.security_audit_logs.name
}

output "guardrail_role_arn" {
  value = aws_iam_role.guardrail_service_role.arn
}

output "bedrock_guardrail_id" {
  description = "Value for SEC_BEDROCK_GUARDRAIL_ID"
  value       = one(aws_bedrock_guardrail.platform[*].guardrail_id)
}

output "bedrock_guardrail_version" {
  description = "Value for SEC_BEDROCK_GUARDRAIL_VERSION"
  value       = one(aws_bedrock_guardrail_version.platform[*].version)
}

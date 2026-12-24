output "log_group_name" {
  value = aws_cloudwatch_log_group.agentops_logs.name
}

output "alarm_arn" {
  value = aws_cloudwatch_metric_alarm.eval_regression_alarm.arn
}

output "xray_sampling_rule_arn" {
  value = aws_xray_sampling_rule.agentops_sampling.arn
}

output "telemetry_export_policy_arn" {
  value = aws_iam_policy.telemetry_export.arn
}

output "aws_region" {
  value = var.aws_region
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.prr_logs.name
}

output "alarm_name" {
  value = aws_cloudwatch_metric_alarm.readiness_blocked.alarm_name
}

output "dashboard_name" {
  value = aws_cloudwatch_dashboard.prr_dashboard.dashboard_name
}

output "auditor_role_arn" {
  value = aws_iam_role.prr_auditor.arn
}

output "budget_name" {
  value = aws_budgets_budget.phase17_monthly_alert.name
}

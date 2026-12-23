output "aws_region" {
  value = var.aws_region
}

output "codebuild_project_name" {
  value = aws_codebuild_project.gate_f_build.name
}

output "artifacts_bucket" {
  value = aws_s3_bucket.sdlc_artifacts.id
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.sdlc_logs.name
}

output "budget_name" {
  value = aws_budgets_budget.phase15_monthly_alert.name
}

output "budget_alerts_topic_arn" {
  value = aws_sns_topic.budget_alerts.arn
}

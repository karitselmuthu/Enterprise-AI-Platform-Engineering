output "finops_log_group_name" {
  value = aws_cloudwatch_log_group.finops_logs.name
}

output "budget_name" {
  value = aws_budgets_budget.monthly_ai_cap.name
}

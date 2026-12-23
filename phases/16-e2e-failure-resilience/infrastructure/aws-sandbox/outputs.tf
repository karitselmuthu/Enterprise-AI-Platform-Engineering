output "aws_region" {
  value = var.aws_region
}

output "api_endpoint" {
  value = aws_apigatewayv2_api.resilience_api.api_endpoint
}

output "lambda_function_name" {
  value = aws_lambda_function.worker.function_name
}

output "state_machine_arn" {
  value = aws_sfn_state_machine.resilience.arn
}

output "dynamodb_table_name" {
  value = aws_dynamodb_table.resilience_state.name
}

output "artifacts_bucket" {
  value = aws_s3_bucket.resilience_artifacts.id
}

output "lambda_log_group" {
  value = aws_cloudwatch_log_group.lambda_logs.name
}

output "sfn_log_group" {
  value = aws_cloudwatch_log_group.sfn_logs.name
}

output "apigw_log_group" {
  value = aws_cloudwatch_log_group.apigw_logs.name
}

output "budget_name" {
  value = aws_budgets_budget.phase16_monthly_alert.name
}

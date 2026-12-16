output "phase" {
  value = "01-api-gateway-ingress"
}

output "api_gateway_id" {
  value = aws_api_gateway_rest_api.ingress.id
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.gateway_logs.name
}

output "lambda_role_arn" {
  value = aws_iam_role.gateway_lambda_role.arn
}

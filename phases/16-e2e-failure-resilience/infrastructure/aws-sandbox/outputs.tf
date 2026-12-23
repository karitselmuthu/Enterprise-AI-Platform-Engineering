output "aws_region" {
  value = var.aws_region
}

output "secondary_region" {
  value = var.secondary_region
}

output "api_endpoint" {
  value = aws_apigatewayv2_api.resilience_api.api_endpoint
}

output "secondary_api_endpoint" {
  value = aws_apigatewayv2_api.sec_resilience_api.api_endpoint
}

output "lambda_function_name" {
  value = aws_lambda_function.worker.function_name
}

output "secondary_lambda_function_name" {
  value = aws_lambda_function.sec_worker.function_name
}

output "state_machine_arn" {
  value = aws_sfn_state_machine.resilience.arn
}

output "secondary_state_machine_arn" {
  value = aws_sfn_state_machine.sec_resilience.arn
}

output "dynamodb_table_name" {
  value = aws_dynamodb_table.resilience_state.name
}

output "secondary_dynamodb_table_name" {
  value = aws_dynamodb_table.sec_resilience_state.name
}

output "artifacts_bucket" {
  value = aws_s3_bucket.resilience_artifacts.id
}

output "secondary_artifacts_bucket" {
  value = aws_s3_bucket.sec_resilience_artifacts.id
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

output "private_zone_id" {
  value = aws_route53_zone.private.zone_id
}

output "private_fqdn" {
  value = "api.eaipe-p16.internal"
}

output "primary_private_ip" {
  value = data.aws_network_interface.primary_vpce_eni.private_ip
}

output "secondary_private_ip" {
  value = data.aws_network_interface.secondary_vpce_eni.private_ip
}

output "route53_health_check_id" {
  value = aws_route53_health_check.primary_private.id
}

output "primary_health_alarm_name" {
  value = aws_cloudwatch_metric_alarm.primary_endpoint_health.alarm_name
}

output "fis_stop_alarm_name" {
  value = aws_cloudwatch_metric_alarm.fis_stop_alarm.alarm_name
}

output "dns_probe_function_name" {
  value = aws_lambda_function.dns_probe.function_name
}

output "fis_template_vpce_disrupt_id" {
  value = aws_fis_experiment_template.vpce_disrupt.id
}

output "fis_template_subnet_disrupt_id" {
  value = aws_fis_experiment_template.subnet_s3_disrupt.id
}

output "fis_log_group" {
  value = aws_cloudwatch_log_group.fis_logs.name
}

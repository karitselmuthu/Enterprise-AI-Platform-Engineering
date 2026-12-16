output "phase" {
  value = "03-workflow-orchestration"
}

output "state_machine_arn" {
  value = aws_sfn_state_machine.service_request.arn
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.workflow_logs.name
}

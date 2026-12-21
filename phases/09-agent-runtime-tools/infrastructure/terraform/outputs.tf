output "phase" {
  value = "09-agent-runtime-tools"
}

output "sessions_table_name" {
  value = aws_dynamodb_table.agent_sessions.name
}

output "agent_log_group" {
  value = aws_cloudwatch_log_group.agent_logs.name
}

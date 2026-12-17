output "phase" {
  value = "04-state-agent-memory"
}

output "table_name" {
  value = aws_dynamodb_table.state_memory.name
}

output "table_arn" {
  value = aws_dynamodb_table.state_memory.arn
}

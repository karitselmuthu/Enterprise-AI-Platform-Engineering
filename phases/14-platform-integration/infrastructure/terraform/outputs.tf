output "log_group_name" {
  value = aws_cloudwatch_log_group.integration_logs.name
}

output "artifacts_bucket" {
  value = aws_s3_bucket.integration_artifacts.id
}

output "events_queue_url" {
  value = aws_sqs_queue.integration_events.url
}

output "state_table" {
  value = aws_dynamodb_table.integration_state.name
}

output "phase" {
  value = "05-messaging-events"
}

output "queue_url" {
  value = aws_sqs_queue.events_queue.url
}

output "dlq_url" {
  value = aws_sqs_queue.events_dlq.url
}

output "idempotency_table_name" {
  value = aws_dynamodb_table.idempotency_ledger.name
}

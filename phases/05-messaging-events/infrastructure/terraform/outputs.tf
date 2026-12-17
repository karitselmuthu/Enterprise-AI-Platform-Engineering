output "phase" {
  value = "05-messaging-events"
}

output "queue_url" {
  value = aws_sqs_queue.events_queue.url
}

output "dlq_url" {
  value = aws_sqs_queue.events_dlq.url
}

output "backup_bucket" {
  value = aws_s3_bucket.dr_backups.id
}

output "dr_state_table" {
  value = aws_dynamodb_table.dr_state.name
}

output "route53_health_check_id" {
  value = aws_route53_health_check.primary_health.id
}

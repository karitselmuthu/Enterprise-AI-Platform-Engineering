output "phase" {
  value = "06-caching-performance"
}

output "origin_table_name" {
  value = aws_dynamodb_table.origin_policies.name
}

output "ttl_ssm_parameter_name" {
  value = aws_ssm_parameter.default_ttl_seconds.name
}

output "elasticache_endpoint" {
  value = var.enable_aws_elasticache ? aws_elasticache_serverless_cache.platform_cache[0].endpoint[0].address : "local-memory-lru (ElastiCache omitted on LocalStack)"
}

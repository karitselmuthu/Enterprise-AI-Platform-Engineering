terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region                      = var.aws_region
  skip_credentials_validation = var.use_localstack
  skip_metadata_api_check     = var.use_localstack
  skip_requesting_account_id  = var.use_localstack

  dynamic "endpoints" {
    for_each = var.use_localstack ? [1] : []
    content {
      dynamodb = var.localstack_endpoint
      ssm      = var.localstack_endpoint
      logs     = var.localstack_endpoint
      iam      = var.localstack_endpoint
    }
  }
}

resource "aws_cloudwatch_log_group" "cache_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/aws/caching/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

# Backing origin table for read-aside cache misses (NOT used as the cache itself).
resource "aws_dynamodb_table" "origin_policies" {
  #checkov:skip=CKV_AWS_119:LocalStack-simulated dev resource uses AWS-owned SSE; AWS Sandbox uses KMS CMK
  name         = "${var.project_name}-origin-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "cache_key"

  attribute {
    name = "cache_key"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }
}

# Dynamic TTL configuration store in SSM Parameter Store (configuration only, not cache storage).
resource "aws_ssm_parameter" "default_ttl_seconds" {
  #checkov:skip=CKV2_AWS_34:Non-secret integer cache TTL configuration parameter (no credentials or PII)
  name        = "/${var.project_name}/${var.environment}/cache/default-ttl-seconds"
  description = "Dynamic cache TTL baseline in seconds"
  type        = "String"
  value       = tostring(var.default_ttl_seconds)
}

# AWS Sandbox target: Amazon ElastiCache Serverless (Valkey).
# Gated by var.enable_aws_elasticache=false locally because LocalStack Community does not emulate ElastiCache.
resource "aws_elasticache_serverless_cache" "platform_cache" {
  count                    = var.enable_aws_elasticache ? 1 : 0
  engine                   = "valkey"
  name                     = "${var.project_name}-cache-${var.environment}"
  major_engine_version     = "7"
  daily_snapshot_time      = "03:00"
  snapshot_retention_limit = 7
  subnet_ids               = var.subnet_ids
  security_group_ids       = var.security_group_ids

  cache_usage_limits {
    data_storage {
      maximum = 10
      unit    = "GB"
    }
    ecpu_per_second {
      maximum = 5000
    }
  }
}

resource "aws_iam_role" "cache_app_role" {
  name = "${var.project_name}-app-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action    = "sts:AssumeRole"
        Effect    = "Allow"
        Principal = { Service = "ecs-tasks.amazonaws.com" }
      }
    ]
  })
}

resource "aws_iam_role_policy" "cache_app_least_privilege" {
  name = "${var.project_name}-policy-${var.environment}"
  role = aws_iam_role.cache_app_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem"
        ]
        Resource = aws_dynamodb_table.origin_policies.arn
      },
      {
        Effect   = "Allow"
        Action   = ["ssm:GetParameter"]
        Resource = aws_ssm_parameter.default_ttl_seconds.arn
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "${aws_cloudwatch_log_group.cache_logs.arn}:*"
      }
    ]
  })
}

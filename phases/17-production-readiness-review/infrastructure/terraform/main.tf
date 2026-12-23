terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

variable "environment" {
  type    = string
  default = "local"
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "use_localstack" {
  type    = bool
  default = true
}

variable "localstack_endpoint" {
  type    = string
  default = "http://localhost:4566"
}

variable "project_name" {
  type    = string
  default = "eaipe-phase17-prr"
}

provider "aws" {
  region                      = var.aws_region
  access_key                  = var.use_localstack ? "test" : null
  secret_key                  = var.use_localstack ? "test" : null
  skip_credentials_validation = var.use_localstack
  skip_metadata_api_check     = var.use_localstack
  skip_requesting_account_id  = var.use_localstack
  s3_use_path_style           = var.use_localstack

  dynamic "endpoints" {
    for_each = var.use_localstack ? [1] : []
    content {
      cloudwatch = var.localstack_endpoint
      iam        = var.localstack_endpoint
      budgets    = var.localstack_endpoint
      kms        = var.localstack_endpoint
      logs       = var.localstack_endpoint
      sts        = var.localstack_endpoint
    }
  }
}

resource "aws_kms_key" "prr_local_cmk" {
  description             = "Phase 17 LocalStack PRR Governance CMK"
  deletion_window_in_days = 7
  enable_key_rotation     = true
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EnableLocalRoot"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::000000000000:root" }
        Action    = "kms:*"
        Resource  = "*"
      }
    ]
  })
}

resource "aws_cloudwatch_log_group" "prr_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.prr_local_cmk.arn
}

resource "aws_cloudwatch_metric_alarm" "prr_blocked_alarm" {
  alarm_name          = "${var.project_name}-blocked-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "ReadinessBlockedCount"
  namespace           = "EAIPE/PRR"
  period              = 60
  statistic           = "Maximum"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  alarm_description   = "Triggers when a Production-Readiness evaluation enters BLOCKED verdict."
}

output "phase" {
  value = "17-production-readiness-review"
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.prr_logs.name
}

output "alarm_name" {
  value = aws_cloudwatch_metric_alarm.prr_blocked_alarm.alarm_name
}

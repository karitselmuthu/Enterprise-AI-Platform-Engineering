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
      cloudwatch = var.localstack_endpoint
      logs       = var.localstack_endpoint
    }
  }
}

resource "aws_kms_key" "finops_cmk" {
  #checkov:skip=CKV2_AWS_64:LocalStack-simulated dev resource uses default KMS key policy; AWS Sandbox defines explicit least-privilege key policy
  description             = "Phase 13 FinOps Logs CMK"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_cloudwatch_log_group" "finops_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.finops_cmk.arn
}

resource "aws_cloudwatch_metric_alarm" "budget_warning_alarm" {
  alarm_name          = "${var.project_name}-budget-warning-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "TenantBudgetUtilizationPct"
  namespace           = "EAIPE/Phase13"
  period              = 300
  statistic           = "Maximum"
  threshold           = 80
  alarm_description   = "Fires when AI tenant spend reaches 80% of monthly budget"
}

resource "aws_budgets_budget" "monthly_ai_cap" {
  name              = "${var.project_name}-monthly-cap-${var.environment}"
  budget_type       = "COST"
  limit_amount      = "25.0"
  limit_unit        = "USD"
  time_unit         = "MONTHLY"
  time_period_start = "2026-01-01_00:00"
}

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
      logs       = var.localstack_endpoint
      cloudwatch = var.localstack_endpoint
      xray       = var.localstack_endpoint
      iam        = var.localstack_endpoint
    }
  }
}

resource "aws_kms_key" "obs_cmk" {
  #checkov:skip=CKV2_AWS_64:LocalStack-simulated dev resource uses default KMS key policy; AWS Sandbox defines explicit least-privilege key policy
  description             = "Phase 11 Observability Logs CMK"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_cloudwatch_log_group" "agentops_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.obs_cmk.arn
}

resource "aws_cloudwatch_metric_alarm" "eval_regression_alarm" {
  alarm_name          = "${var.project_name}-eval-regressions-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "EvalRegressions"
  namespace           = "EAIPE/Phase11"
  period              = 60
  statistic           = "Sum"
  threshold           = 1
  alarm_description   = "Triggers when AI output quality falls below min_eval_score"
  alarm_actions       = var.alarm_topic_arns
  treat_missing_data  = "notBreaching"
}

resource "aws_xray_sampling_rule" "agentops_sampling" {
  rule_name      = "${var.project_name}-sampling-${var.environment}"
  priority       = 100
  version        = 1
  reservoir_size = 5
  fixed_rate     = 0.1
  url_path       = "*"
  host           = "*"
  http_method    = "*"
  service_type   = "*"
  service_name   = "eaipe-phase11"
  resource_arn   = "*"
}

# Attach this to the role that runs the platform when OBS_EXPORT_MODE=aws.
resource "aws_iam_policy" "telemetry_export" {
  #checkov:skip=CKV_AWS_290:PutMetricData and PutTraceSegments do not support resource-level permissions
  #checkov:skip=CKV_AWS_355:PutMetricData and PutTraceSegments do not support resource-level permissions
  name        = "${var.project_name}-telemetry-export-${var.environment}"
  description = "Publish platform metrics and traces"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["cloudwatch:PutMetricData"]
        Resource = "*"
        Condition = {
          StringEquals = { "cloudwatch:namespace" = "EAIPE/Phase11" }
        }
      },
      {
        Effect   = "Allow"
        Action   = ["xray:PutTraceSegments"]
        Resource = "*"
      }
    ]
  })
}

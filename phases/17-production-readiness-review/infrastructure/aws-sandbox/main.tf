terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.23"
    }
  }
}

# Dedicated AWS Sandbox provider: NO LocalStack endpoints, NO skip_* flags.
# Uses active AWS CLI session (`aws login` or AWS_PROFILE) targeting ap-south-1.
provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile

  default_tags {
    tags = {
      Project     = var.project_name
      Phase       = "17-production-readiness-review"
      Environment = var.environment
      ManagedBy   = "terraform"
      CostCenter  = "eaipe-aws-sandbox"
    }
  }
}

data "aws_caller_identity" "current" {}

resource "aws_kms_key" "prr_cmk" {
  description             = "Phase 17 AWS Sandbox PRR Governance CMK (${var.aws_region})"
  deletion_window_in_days = 7
  enable_key_rotation     = true

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "EnableRootPermissions"
        Effect = "Allow"
        Principal = {
          AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root"
        }
        Action   = "kms:*"
        Resource = "*"
      },
      {
        Sid    = "AllowCloudWatchLogsEncryption"
        Effect = "Allow"
        Principal = {
          Service = "logs.${var.aws_region}.amazonaws.com"
        }
        Action = [
          "kms:Encrypt*",
          "kms:Decrypt*",
          "kms:ReEncrypt*",
          "kms:GenerateDataKey*",
          "kms:Describe*",
        ]
        Resource = "*"
        Condition = {
          ArnLike = {
            "kms:EncryptionContext:aws:logs:arn" = "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:*"
          }
        }
      },
      {
        Sid    = "AllowBudgetsPublishToEncryptedSns"
        Effect = "Allow"
        Principal = {
          Service = "budgets.amazonaws.com"
        }
        Action = [
          "kms:Decrypt",
          "kms:GenerateDataKey*",
        ]
        Resource = "*"
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      },
    ]
  })
}

resource "aws_cloudwatch_log_group" "prr_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.prr_cmk.arn
}

resource "aws_sns_topic" "prr_alerts" {
  name              = "${var.project_name}-alerts-${var.environment}"
  kms_master_key_id = aws_kms_key.prr_cmk.arn
}

resource "aws_sns_topic_policy" "prr_alerts_policy" {
  arn = aws_sns_topic.prr_alerts.arn
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowBudgetsAndCloudWatchPublish"
        Effect    = "Allow"
        Principal = { Service = ["budgets.amazonaws.com", "cloudwatch.amazonaws.com"] }
        Action    = "sns:Publish"
        Resource  = aws_sns_topic.prr_alerts.arn
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

resource "aws_cloudwatch_metric_alarm" "readiness_blocked" {
  alarm_name          = "${var.project_name}-blocked-alarm-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "ReadinessBlockedCount"
  namespace           = "EAIPE/PRR"
  period              = 60
  statistic           = "Maximum"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  alarm_description   = "Triggers when Phase 17 PRR detects blocking findings."
  alarm_actions       = [aws_sns_topic.prr_alerts.arn]
}

resource "aws_cloudwatch_dashboard" "prr_dashboard" {
  dashboard_name = "${var.project_name}-dashboard-${var.environment}"
  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          title   = "Phase 17 PRR — Blocked Readiness Checks"
          metrics = [["EAIPE/PRR", "ReadinessBlockedCount"]]
          period  = 60
          stat    = "Maximum"
          region  = var.aws_region
        }
      }
    ]
  })
}

resource "aws_iam_role" "prr_auditor" {
  name = "${var.project_name}-auditor-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root" }
        Action    = "sts:AssumeRole"
        Condition = {
          StringEquals = {
            "aws:PrincipalAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "prr_auditor_policy" {
  name = "${var.project_name}-auditor-policy-${var.environment}"
  role = aws_iam_role.prr_auditor.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"]
        Resource = "${aws_cloudwatch_log_group.prr_logs.arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["cloudwatch:DescribeAlarms", "cloudwatch:GetDashboard"]
        Resource = [aws_cloudwatch_metric_alarm.readiness_blocked.arn, aws_cloudwatch_dashboard.prr_dashboard.dashboard_arn]
      },
      {
        Effect   = "Allow"
        Action   = ["cloudwatch:PutMetricData"]
        Resource = "*"
        Condition = {
          StringEquals = {
            "cloudwatch:namespace" = "EAIPE/PRR"
          }
        }
      },
      {
        Effect   = "Allow"
        Action   = ["budgets:ViewBudget"]
        Resource = "arn:aws:budgets::${data.aws_caller_identity.current.account_id}:budget/${aws_budgets_budget.phase17_monthly_alert.name}"
      },
    ]
  })
}

resource "aws_budgets_budget" "phase17_monthly_alert" {
  name              = "${var.project_name}-monthly-alert-${var.environment}"
  budget_type       = "COST"
  limit_amount      = tostring(var.monthly_budget_usd)
  limit_unit        = "USD"
  time_unit         = "MONTHLY"
  time_period_start = "2026-01-01_00:00"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.budget_alert_emails
    subscriber_sns_topic_arns  = [aws_sns_topic.prr_alerts.arn]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = var.budget_alert_emails
    subscriber_sns_topic_arns  = [aws_sns_topic.prr_alerts.arn]
  }
}

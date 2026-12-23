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
# Uses the active AWS CLI profile/session (`aws login` or AWS_PROFILE) and targets ap-south-1.
provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile

  default_tags {
    tags = {
      Project           = var.project_name
      Phase             = "15-ai-sdlc-integration"
      Environment       = var.environment
      ManagedBy         = "terraform"
      ProviderMode      = "mock"
      FailureInjection  = "software-only"
      ArtifactRetention = "${var.artifact_retention_days}d"
      CostCenter        = "eaipe-aws-sandbox"
    }
  }
}

data "aws_caller_identity" "current" {}

resource "aws_kms_key" "sdlc_sandbox_cmk" {
  description             = "Phase 15 AWS Sandbox AI SDLC CMK (${var.aws_region})"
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
            "kms:EncryptionContext:aws:logs:arn" = "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:/aws/eaipe/${var.project_name}-${var.environment}"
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

resource "aws_cloudwatch_log_group" "sdlc_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.sdlc_sandbox_cmk.arn
}

resource "aws_s3_bucket" "sdlc_artifacts" {
  #checkov:skip=CKV2_AWS_62:Ephemeral sandbox bucket; bucket event notifications not required for mock SDLC verification
  #checkov:skip=CKV_AWS_18:Ephemeral sandbox bucket; CloudWatch audit logs capture artifact writes
  #checkov:skip=CKV_AWS_144:Ephemeral 7d sandbox artifacts; cross-region replication not needed for single-region sandbox
  bucket        = "${var.project_name}-artifacts-${data.aws_caller_identity.current.account_id}-${var.aws_region}-${var.environment}"
  force_destroy = true
}

resource "aws_s3_bucket_versioning" "sdlc_artifacts_versioning" {
  bucket = aws_s3_bucket.sdlc_artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "sdlc_artifacts_sse" {
  bucket = aws_s3_bucket.sdlc_artifacts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.sdlc_sandbox_cmk.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "sdlc_artifacts_block" {
  bucket                  = aws_s3_bucket.sdlc_artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "sdlc_artifacts_lifecycle" {
  bucket = aws_s3_bucket.sdlc_artifacts.id

  rule {
    id     = "expire-temporary-sdlc-artifacts"
    status = "Enabled"

    filter {}

    expiration {
      days = var.artifact_retention_days
    }

    noncurrent_version_expiration {
      noncurrent_days = var.artifact_retention_days
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

resource "aws_iam_role" "codebuild_role" {
  name = "${var.project_name}-codebuild-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "codebuild.amazonaws.com"
        }
        Action = "sts:AssumeRole"
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "codebuild_policy" {
  name = "${var.project_name}-codebuild-policy-${var.environment}"
  role = aws_iam_role.codebuild_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.sdlc_logs.arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
        Resource = [aws_s3_bucket.sdlc_artifacts.arn, "${aws_s3_bucket.sdlc_artifacts.arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource = aws_kms_key.sdlc_sandbox_cmk.arn
      }
    ]
  })
}

resource "aws_codebuild_project" "gate_f_build" {
  name           = "${var.project_name}-gate-f-${var.environment}"
  description    = "Phase 15 AI SDLC mock-provider platform verification build (${var.aws_region})"
  service_role   = aws_iam_role.codebuild_role.arn
  encryption_key = aws_kms_key.sdlc_sandbox_cmk.arn
  build_timeout  = 10

  artifacts {
    type                = "S3"
    location            = aws_s3_bucket.sdlc_artifacts.id
    encryption_disabled = false
  }

  environment {
    compute_type    = "BUILD_GENERAL1_SMALL"
    image           = "aws/codebuild/standard:7.0"
    type            = "LINUX_CONTAINER"
    privileged_mode = false

    environment_variable {
      name  = "SDLC_PROVIDER_MODE"
      value = "mock"
    }

    environment_variable {
      name  = "SDLC_FAILURE_INJECTION_MODE"
      value = "software-only"
    }
  }

  logs_config {
    cloudwatch_logs {
      group_name = aws_cloudwatch_log_group.sdlc_logs.name
      status     = "ENABLED"
    }
  }

  source {
    type      = "NO_SOURCE"
    buildspec = "version: 0.2\nphases:\n  build:\n    commands:\n      - echo \"Mock Phase 15 validation placeholder (software-only failure injection)\"\n"
  }
}

resource "aws_sns_topic" "budget_alerts" {
  name              = "${var.project_name}-budget-alerts-${var.environment}"
  kms_master_key_id = aws_kms_key.sdlc_sandbox_cmk.arn
}

resource "aws_sns_topic_policy" "budget_alerts_policy" {
  arn = aws_sns_topic.budget_alerts.arn

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowAwsBudgetsPublish"
        Effect = "Allow"
        Principal = {
          Service = "budgets.amazonaws.com"
        }
        Action   = "sns:Publish"
        Resource = aws_sns_topic.budget_alerts.arn
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

resource "aws_budgets_budget" "phase15_monthly_alert" {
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
    subscriber_sns_topic_arns  = [aws_sns_topic.budget_alerts.arn]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = var.budget_alert_emails
    subscriber_sns_topic_arns  = [aws_sns_topic.budget_alerts.arn]
  }
}

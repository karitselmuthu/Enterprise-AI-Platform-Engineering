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
      codebuild = var.localstack_endpoint
      s3        = var.localstack_endpoint
      iam       = var.localstack_endpoint
      logs      = var.localstack_endpoint
    }
  }
}

data "aws_caller_identity" "current" {}

resource "aws_kms_key" "sdlc_cmk" {
  #checkov:skip=CKV2_AWS_64:LocalStack-simulated dev resource uses default KMS key policy; AWS Sandbox defines explicit least-privilege key policy
  description             = "Phase 15 AI SDLC Integration CMK"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_cloudwatch_log_group" "sdlc_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.sdlc_cmk.arn
}

resource "aws_s3_bucket" "sdlc_artifacts" {
  #checkov:skip=CKV2_AWS_62:LocalStack-simulated dev resource; bucket event notifications not required for local SDLC tests
  #checkov:skip=CKV_AWS_18:LocalStack-simulated dev resource; S3 server access logging not enabled in local dev
  #checkov:skip=CKV2_AWS_61:LocalStack-simulated dev resource; lifecycle rules applied in AWS Sandbox
  #checkov:skip=CKV_AWS_144:LocalStack-simulated dev resource; cross-region replication not required for local SDLC artifacts
  bucket        = "${var.project_name}-artifacts-${var.environment}"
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
      kms_master_key_id = aws_kms_key.sdlc_cmk.arn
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
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = "${aws_s3_bucket.sdlc_artifacts.arn}/*"
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource = aws_kms_key.sdlc_cmk.arn
      }
    ]
  })
}

resource "aws_codebuild_project" "gate_f_build" {
  name           = "${var.project_name}-gate-f-${var.environment}"
  description    = "Phase 15 AI SDLC Gate F verification build"
  service_role   = aws_iam_role.codebuild_role.arn
  encryption_key = aws_kms_key.sdlc_cmk.arn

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
  }

  logs_config {
    cloudwatch_logs {
      group_name = aws_cloudwatch_log_group.sdlc_logs.name
      status     = "ENABLED"
    }
  }

  source {
    type      = "NO_SOURCE"
    buildspec = "version: 0.2\nphases:\n  build:\n    commands:\n      - ./phases/15-ai-sdlc-integration/scripts/validate.sh\n"
  }
}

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
  default = "eaipe-phase16-resilience"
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
      apigatewayv2  = var.localstack_endpoint
      lambda        = var.localstack_endpoint
      stepfunctions = var.localstack_endpoint
      dynamodb      = var.localstack_endpoint
      s3            = var.localstack_endpoint
      iam           = var.localstack_endpoint
      kms           = var.localstack_endpoint
      logs          = var.localstack_endpoint
      sts           = var.localstack_endpoint
    }
  }
}

resource "aws_kms_key" "resilience_local_cmk" {
  description             = "Phase 16 LocalStack E2E Resilience CMK"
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

resource "aws_cloudwatch_log_group" "resilience_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.resilience_local_cmk.arn
}

resource "aws_dynamodb_table" "resilience_state" {
  name         = "${var.project_name}-state-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "idempotency_key"

  attribute {
    name = "idempotency_key"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.resilience_local_cmk.arn
  }
}

resource "aws_s3_bucket" "resilience_artifacts" {
  #checkov:skip=CKV_AWS_144:LocalStack-simulated dev bucket
  #checkov:skip=CKV_AWS_18:LocalStack-simulated dev bucket; CloudWatch logs capture events
  #checkov:skip=CKV2_AWS_62:LocalStack-simulated dev bucket event notifications out of scope
  bucket        = "${var.project_name}-artifacts-${var.environment}"
  force_destroy = true
}

resource "aws_s3_bucket_versioning" "resilience_versioning" {
  bucket = aws_s3_bucket.resilience_artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "resilience_sse" {
  bucket = aws_s3_bucket.resilience_artifacts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.resilience_local_cmk.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "resilience_public_block" {
  bucket                  = aws_s3_bucket.resilience_artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "resilience_lifecycle" {
  bucket = aws_s3_bucket.resilience_artifacts.id
  rule {
    id     = "expire-local-artifacts"
    status = "Enabled"
    filter {}
    expiration {
      days = 7
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

output "phase" {
  value = "16-e2e-failure-resilience"
}

output "state_table_name" {
  value = aws_dynamodb_table.resilience_state.name
}

output "artifacts_bucket" {
  value = aws_s3_bucket.resilience_artifacts.id
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.resilience_logs.name
}

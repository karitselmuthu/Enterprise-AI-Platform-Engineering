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
      apigateway    = var.localstack_endpoint
      lambda        = var.localstack_endpoint
      stepfunctions = var.localstack_endpoint
      dynamodb      = var.localstack_endpoint
      sqs           = var.localstack_endpoint
      s3            = var.localstack_endpoint
      logs          = var.localstack_endpoint
    }
  }
}

resource "aws_kms_key" "integration_cmk" {
  description             = "Phase 14 Platform Integration CMK"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_cloudwatch_log_group" "integration_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.integration_cmk.arn
}

resource "aws_s3_bucket" "integration_artifacts" {
  bucket        = "${var.project_name}-artifacts-${var.environment}"
  force_destroy = true
}

resource "aws_s3_bucket_versioning" "integration_artifacts_versioning" {
  bucket = aws_s3_bucket.integration_artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "integration_artifacts_sse" {
  bucket = aws_s3_bucket.integration_artifacts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.integration_cmk.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "integration_artifacts_block" {
  bucket                  = aws_s3_bucket.integration_artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_sqs_queue" "integration_events" {
  name                    = "${var.project_name}-events-${var.environment}"
  sqs_managed_sse_enabled = true
}

resource "aws_dynamodb_table" "integration_state" {
  name         = "${var.project_name}-state-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "correlation_id"

  attribute {
    name = "correlation_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.integration_cmk.arn
  }
}

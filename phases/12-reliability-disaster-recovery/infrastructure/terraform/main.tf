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
      s3       = var.localstack_endpoint
      dynamodb = var.localstack_endpoint
      route53  = var.localstack_endpoint
      logs     = var.localstack_endpoint
    }
  }
}

resource "aws_kms_key" "dr_cmk" {
  #checkov:skip=CKV2_AWS_64:LocalStack-simulated dev resource uses default KMS key policy; AWS Sandbox defines explicit least-privilege key policy
  description             = "Phase 12 DR S3/DynamoDB/Logs CMK"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_s3_bucket" "dr_backups" {
  #checkov:skip=CKV2_AWS_62:LocalStack-simulated dev resource; bucket event notifications not required for DR snapshot storage
  #checkov:skip=CKV_AWS_18:LocalStack-simulated dev resource; S3 server access logging not enabled in local dev
  #checkov:skip=CKV2_AWS_61:LocalStack-simulated dev resource; lifecycle rules applied in AWS Sandbox
  #checkov:skip=CKV_AWS_144:LocalStack-simulated dev resource; cross-region replication simulated at application layer locally
  bucket        = "${var.project_name}-backups-${var.environment}"
  force_destroy = true
}

resource "aws_s3_bucket_versioning" "dr_backups_versioning" {
  bucket = aws_s3_bucket.dr_backups.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "dr_backups_sse" {
  bucket = aws_s3_bucket.dr_backups.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.dr_cmk.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "dr_backups_block" {
  bucket                  = aws_s3_bucket.dr_backups.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_dynamodb_table" "dr_state" {
  name         = "${var.project_name}-state-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "snapshot_id"

  attribute {
    name = "snapshot_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.dr_cmk.arn
  }
}

resource "aws_route53_health_check" "primary_health" {
  fqdn              = "primary.eaipe.internal"
  port              = 443
  type              = "HTTPS"
  resource_path     = "/health"
  failure_threshold = 2
  request_interval  = 30
}

resource "aws_cloudwatch_log_group" "dr_logs" {
  name              = "/aws/eaipe/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.dr_cmk.arn
}

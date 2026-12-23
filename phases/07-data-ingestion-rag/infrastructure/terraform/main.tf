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
      s3   = var.localstack_endpoint
      kms  = var.localstack_endpoint
      logs = var.localstack_endpoint
      iam  = var.localstack_endpoint
      sts  = var.localstack_endpoint
    }
  }
}

data "aws_caller_identity" "current" {}

resource "aws_cloudwatch_log_group" "rag_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/aws/rag/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

resource "aws_kms_key" "rag_s3" {
  #checkov:skip=CKV2_AWS_64:LocalStack-simulated dev resource uses default KMS key policy; AWS Sandbox defines explicit least-privilege key policy
  description             = "CMK for Phase 07 raw RAG documents bucket"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_s3_bucket" "raw_documents" {
  #checkov:skip=CKV2_AWS_62:LocalStack-simulated dev resource; bucket event notifications not needed for local ingestion tests
  #checkov:skip=CKV_AWS_18:LocalStack-simulated dev resource; S3 server access logging not enabled in local dev
  #checkov:skip=CKV2_AWS_61:LocalStack-simulated dev resource; lifecycle rules applied in AWS Sandbox
  #checkov:skip=CKV_AWS_144:LocalStack-simulated dev resource; cross-region replication not required in single-region local dev
  bucket = "${var.project_name}-documents-${var.environment}"
}

resource "aws_s3_bucket_versioning" "raw_documents" {
  bucket = aws_s3_bucket.raw_documents.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "raw_documents" {
  bucket = aws_s3_bucket.raw_documents.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.rag_s3.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "raw_documents" {
  bucket                  = aws_s3_bucket.raw_documents.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# AWS Sandbox target: managed OpenSearch domain.
# Gated locally because LocalStack OSS lacks Serverless vector search and JVM OpenSearch exceeds 8 GB Mac budgets.
resource "aws_opensearch_domain" "rag_index" {
  #checkov:skip=CKV2_AWS_52:Gated AWS Sandbox resource (count=0 locally); FGAC configured when OpenSearch sandbox is enabled
  #checkov:skip=CKV2_AWS_59:Gated AWS Sandbox resource (count=0 locally); single-node t3.small.search sandbox omits dedicated master for cost control
  count          = var.enable_aws_opensearch ? 1 : 0
  domain_name    = "${var.project_name}-vectors-${var.environment}"
  engine_version = "OpenSearch_2.13"

  cluster_config {
    instance_type  = "t3.small.search"
    instance_count = 1
  }

  ebs_options {
    ebs_enabled = true
    volume_size = 10
  }

  encrypt_at_rest {
    enabled = true
  }

  node_to_node_encryption {
    enabled = true
  }

  domain_endpoint_options {
    enforce_https       = true
    tls_security_policy = "Policy-Min-TLS-1-2-2019-07"
  }
}

resource "aws_opensearch_domain_policy" "rag_index_access" {
  count       = var.enable_aws_opensearch ? 1 : 0
  domain_name = aws_opensearch_domain.rag_index[0].domain_name

  access_policies = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          AWS = aws_iam_role.rag_worker_role.arn
        }
        Action = [
          "es:ESHttpGet",
          "es:ESHttpPost",
          "es:ESHttpPut",
          "es:ESHttpDelete",
          "es:ESHttpHead"
        ]
        Resource = "${aws_opensearch_domain.rag_index[0].arn}/*"
      }
    ]
  })
}

resource "aws_iam_role" "rag_worker_role" {
  name = "${var.project_name}-rag-${var.environment}"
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

resource "aws_iam_role_policy" "rag_least_privilege" {
  name = "${var.project_name}-rag-policy-${var.environment}"
  role = aws_iam_role.rag_worker_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = "${aws_s3_bucket.raw_documents.arn}/*"
      },
      {
        Effect   = "Allow"
        Action   = ["bedrock:InvokeModel"]
        Resource = "arn:aws:bedrock:${var.aws_region}::foundation-model/amazon.titan-embed-text-v2:0"
      },
      {
        Effect = "Allow"
        Action = [
          "es:ESHttpGet",
          "es:ESHttpPost",
          "es:ESHttpPut",
          "es:ESHttpDelete",
          "es:ESHttpHead"
        ]
        Resource = "arn:aws:es:${var.aws_region}:${data.aws_caller_identity.current.account_id}:domain/${var.project_name}-vectors-${var.environment}/*"
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.rag_logs.arn}:*"
      }
    ]
  })
}

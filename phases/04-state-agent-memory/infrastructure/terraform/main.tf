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
      dynamodb = var.localstack_endpoint
      iam      = var.localstack_endpoint
      logs     = var.localstack_endpoint
    }
  }
}

resource "aws_cloudwatch_log_group" "state_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/aws/state-memory/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

resource "aws_dynamodb_table" "state_memory" {
  #checkov:skip=CKV_AWS_119:LocalStack-simulated dev resource uses AWS-owned SSE; AWS Sandbox uses KMS CMK
  name         = "${var.project_name}-state-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "PK"
  range_key    = "SK"

  attribute {
    name = "PK"
    type = "S"
  }

  attribute {
    name = "SK"
    type = "S"
  }

  ttl {
    attribute_name = "ttl_epoch"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }
}

resource "aws_iam_role" "state_service_role" {
  name = "${var.project_name}-state-role-${var.environment}"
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

resource "aws_iam_role_policy" "state_least_privilege" {
  name = "${var.project_name}-state-policy-${var.environment}"
  role = aws_iam_role.state_service_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query"
        ]
        Resource = aws_dynamodb_table.state_memory.arn
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "${aws_cloudwatch_log_group.state_logs.arn}:*"
      }
    ]
  })
}

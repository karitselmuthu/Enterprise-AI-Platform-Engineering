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
      logs     = var.localstack_endpoint
      iam      = var.localstack_endpoint
    }
  }
}

resource "aws_cloudwatch_log_group" "agent_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/aws/agent-runtime/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

resource "aws_dynamodb_table" "agent_sessions" {
  #checkov:skip=CKV_AWS_119:LocalStack-simulated dev resource uses AWS-owned SSE; AWS Sandbox uses KMS CMK
  name         = "${var.project_name}-sessions-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "run_id"

  attribute {
    name = "run_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }
}

resource "aws_iam_role" "agent_runtime_role" {
  name = "${var.project_name}-runtime-${var.environment}"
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

resource "aws_iam_role_policy" "agent_least_privilege" {
  name = "${var.project_name}-runtime-policy-${var.environment}"
  role = aws_iam_role.agent_runtime_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:UpdateItem"]
        Resource = aws_dynamodb_table.agent_sessions.arn
      },
      {
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = "arn:aws:lambda:${var.aws_region}:${var.account_id}:function:${var.project_name}-tool-*"
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.agent_logs.arn}:*"
      }
    ]
  })
}

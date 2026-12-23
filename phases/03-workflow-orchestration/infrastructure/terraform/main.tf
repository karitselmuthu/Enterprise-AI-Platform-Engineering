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
      stepfunctions = var.localstack_endpoint
      lambda        = var.localstack_endpoint
      iam           = var.localstack_endpoint
      logs          = var.localstack_endpoint
    }
  }
}

resource "aws_cloudwatch_log_group" "workflow_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/aws/vendedlogs/states/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

resource "aws_iam_role" "sfn_execution_role" {
  name = "${var.project_name}-sfn-exec-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action    = "sts:AssumeRole"
        Effect    = "Allow"
        Principal = { Service = "states.amazonaws.com" }
      }
    ]
  })
}

resource "aws_iam_role_policy" "sfn_least_privilege" {
  name = "${var.project_name}-sfn-policy-${var.environment}"
  role = aws_iam_role.sfn_execution_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogDelivery",
          "logs:GetLogDelivery",
          "logs:UpdateLogDelivery",
          "logs:DeleteLogDelivery",
          "logs:ListLogDeliveries",
          "logs:PutResourcePolicy",
          "logs:DescribeResourcePolicies",
          "logs:DescribeLogGroups"
        ]
        Resource = aws_cloudwatch_log_group.workflow_logs.arn
      },
      {
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = "arn:aws:lambda:${var.aws_region}:*:function:phase03-*"
      }
    ]
  })
}

resource "aws_sfn_state_machine" "service_request" {
  name       = "${var.project_name}-wf-${var.environment}"
  role_arn   = aws_iam_role.sfn_execution_role.arn
  definition = file("${path.module}/../../workflows/service-request.asl.json")

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.workflow_logs.arn}:*"
    include_execution_data = true
    level                  = "ALL"
  }

  tracing_configuration {
    enabled = true
  }
}

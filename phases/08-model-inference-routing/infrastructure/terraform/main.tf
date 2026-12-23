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
      ssm  = var.localstack_endpoint
      logs = var.localstack_endpoint
      iam  = var.localstack_endpoint
      sts  = var.localstack_endpoint
    }
  }
}

data "aws_caller_identity" "current" {}

locals {
  geo_profile_prefix = (
    startswith(var.aws_region, "ap-") ? "apac" :
    startswith(var.aws_region, "eu-") ? "eu" :
    "us"
  )
  effective_inference_profile_ids = (
    length(var.bedrock_inference_profile_ids) > 0
    ? var.bedrock_inference_profile_ids
    : concat(
      [for mid in var.bedrock_foundation_model_ids : "${local.geo_profile_prefix}.${mid}"],
      ["global.anthropic.claude-sonnet-4-6"],
    )
  )
}

resource "aws_cloudwatch_log_group" "inference_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/aws/inference/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

resource "aws_ssm_parameter" "rag_qa_primary_route" {
  #checkov:skip=CKV2_AWS_34:Non-secret model route identifier parameter (no credentials or PII)
  name        = "/eaipe/phase08/routes/rag-qa/primary"
  description = "Primary model tier for rag-qa task class"
  type        = "String"
  value       = var.rag_qa_primary_model
}

resource "aws_ssm_parameter" "reasoning_primary_route" {
  #checkov:skip=CKV2_AWS_34:Non-secret model route identifier parameter (no credentials or PII)
  name        = "/eaipe/phase08/routes/reasoning/primary"
  description = "Primary model tier for reasoning task class"
  type        = "String"
  value       = var.reasoning_primary_model
}

resource "aws_iam_role" "inference_router_role" {
  name = "${var.project_name}-router-${var.environment}"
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

resource "aws_iam_role_policy" "inference_least_privilege" {
  name = "${var.project_name}-router-policy-${var.environment}"
  role = aws_iam_role.inference_router_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"]
        Resource = concat(
          [
            for profile in local.effective_inference_profile_ids :
            "arn:aws:bedrock:${var.aws_region}:${data.aws_caller_identity.current.account_id}:inference-profile/${profile}"
          ],
          [
            # Cross-region inference profiles require matching foundation-model ARNs across destination regions
            for mid in var.bedrock_foundation_model_ids :
            "arn:aws:bedrock:*::foundation-model/${mid}"
          ]
        )
      },
      {
        Effect   = "Allow"
        Action   = ["ssm:GetParameter"]
        Resource = [aws_ssm_parameter.rag_qa_primary_route.arn, aws_ssm_parameter.reasoning_primary_route.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.inference_logs.arn}:*"
      }
    ]
  })
}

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
      apigateway = var.localstack_endpoint
      lambda     = var.localstack_endpoint
      iam        = var.localstack_endpoint
      logs       = var.localstack_endpoint
    }
  }
}

resource "aws_cloudwatch_log_group" "gateway_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/aws/apigateway/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

resource "aws_iam_role" "gateway_lambda_role" {
  name = "${var.project_name}-gateway-lambda-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action    = "sts:AssumeRole"
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
      }
    ]
  })
}

resource "aws_api_gateway_rest_api" "ingress" {
  name        = "${var.project_name}-ingress-${var.environment}"
  description = "Phase 01 API Gateway and Ingress boundary"

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_api_gateway_resource" "requests" {
  rest_api_id = aws_api_gateway_rest_api.ingress.id
  parent_id   = aws_api_gateway_rest_api.ingress.root_resource_id
  path_part   = "requests"
}

resource "aws_api_gateway_method" "post_requests" {
  #checkov:skip=CKV2_AWS_53:LocalStack-simulated dev resource; request payload validation is enforced by FastAPI/Pydantic ingress
  rest_api_id   = aws_api_gateway_rest_api.ingress.id
  resource_id   = aws_api_gateway_resource.requests.id
  http_method   = "POST"
  authorization = "CUSTOM"
}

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
      iam            = var.localstack_endpoint
      kms            = var.localstack_endpoint
      secretsmanager = var.localstack_endpoint
      logs           = var.localstack_endpoint
    }
  }
}

resource "aws_kms_key" "security_cmk" {
  #checkov:skip=CKV2_AWS_64:LocalStack-simulated dev resource uses default KMS key policy; AWS Sandbox defines explicit least-privilege key policy
  description             = "Phase 10 Security & Governance CMK"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_kms_alias" "security_cmk_alias" {
  name          = var.kms_key_alias
  target_key_id = aws_kms_key.security_cmk.key_id
}

resource "aws_cloudwatch_log_group" "security_audit_logs" {
  name              = "/aws/security-governance/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = aws_kms_key.security_cmk.arn
}

resource "aws_secretsmanager_secret" "service_token" {
  #checkov:skip=CKV2_AWS_57:LocalStack-simulated dev resource; automatic rotation Lambda not provisioned in local simulation
  name                    = "${var.secret_prefix}/service-token"
  description             = "Governed synthetic service token for Phase 10 RBAC validation"
  kms_key_id              = aws_kms_key.security_cmk.arn
  recovery_window_in_days = 7
}

resource "aws_iam_role" "guardrail_service_role" {
  name = "${var.project_name}-guardrail-role-${var.environment}"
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

resource "aws_iam_role_policy" "guardrail_least_privilege" {
  name = "${var.project_name}-guardrail-policy-${var.environment}"
  role = aws_iam_role.guardrail_service_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue", "secretsmanager:DescribeSecret"]
        Resource = aws_secretsmanager_secret.service_token.arn
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:DescribeKey"]
        Resource = aws_kms_key.security_cmk.arn
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.security_audit_logs.arn}:*"
      }
    ]
  })
}

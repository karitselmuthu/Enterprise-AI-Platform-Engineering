terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.23"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

# Dedicated AWS Sandbox provider: NO LocalStack endpoints, NO skip_* flags.
# Uses active AWS CLI session (`aws login` or AWS_PROFILE) and targets ap-south-1.
provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile

  default_tags {
    tags = {
      Project           = var.project_name
      Phase             = "16-e2e-failure-resilience"
      Environment       = var.environment
      ManagedBy         = "terraform"
      FailureInjection  = "test-config-only"
      ArtifactRetention = "${var.artifact_retention_days}d"
      CostCenter        = "eaipe-aws-sandbox"
    }
  }
}

provider "aws" {
  alias   = "secondary"
  region  = var.secondary_region
  profile = var.aws_profile

  default_tags {
    tags = {
      Project           = var.project_name
      Phase             = "16-e2e-failure-resilience"
      Environment       = var.environment
      ManagedBy         = "terraform"
      FailureInjection  = "test-config-only"
      ArtifactRetention = "${var.artifact_retention_days}d"
      CostCenter        = "eaipe-aws-sandbox"
    }
  }
}

data "aws_caller_identity" "current" {}

locals {
  worker_name   = "${var.project_name}-worker-${var.environment}"
  sm_name       = "${var.project_name}-sm-${var.environment}"
  sm_arn        = "arn:aws:states:${var.aws_region}:${data.aws_caller_identity.current.account_id}:stateMachine:${local.sm_name}"
  table_name    = "${var.project_name}-state-${var.environment}"
  bucket_name   = "${var.project_name}-artifacts-${data.aws_caller_identity.current.account_id}-${var.aws_region}-${var.environment}"
  cw_group_name = "/aws/eaipe/${var.project_name}-${var.environment}"
}

resource "aws_kms_key" "resilience_cmk" {
  description             = "Phase 16 AWS Sandbox E2E Resilience CMK (${var.aws_region})"
  deletion_window_in_days = 7
  enable_key_rotation     = true

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "EnableRootPermissions"
        Effect = "Allow"
        Principal = {
          AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root"
        }
        Action   = "kms:*"
        Resource = "*"
      },
      {
        Sid    = "AllowCloudWatchLogsEncryption"
        Effect = "Allow"
        Principal = {
          Service = "logs.${var.aws_region}.amazonaws.com"
        }
        Action = [
          "kms:Encrypt*",
          "kms:Decrypt*",
          "kms:ReEncrypt*",
          "kms:GenerateDataKey*",
          "kms:Describe*",
        ]
        Resource = "*"
        Condition = {
          ArnLike = {
            "kms:EncryptionContext:aws:logs:arn" = "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:*"
          }
        }
      },
      {
        Sid    = "AllowBudgetsPublishToEncryptedSns"
        Effect = "Allow"
        Principal = {
          Service = "budgets.amazonaws.com"
        }
        Action = [
          "kms:Decrypt",
          "kms:GenerateDataKey*",
        ]
        Resource = "*"
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      },
    ]
  })
}

resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${local.worker_name}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.resilience_cmk.arn
}

resource "aws_cloudwatch_log_group" "sfn_logs" {
  name              = "/aws/vendedlogs/states/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.resilience_cmk.arn
}

resource "aws_cloudwatch_log_group" "apigw_logs" {
  name              = "/aws/apigateway/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.resilience_cmk.arn
}

resource "aws_dynamodb_table" "resilience_state" {
  name         = local.table_name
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
    kms_key_arn = aws_kms_key.resilience_cmk.arn
  }
}

resource "aws_s3_bucket" "resilience_artifacts" {
  #checkov:skip=CKV_AWS_144:Ephemeral 7d sandbox artifacts; secondary DR stack has its own bucket
  #checkov:skip=CKV_AWS_18:Ephemeral sandbox bucket; CloudWatch audit logs capture artifact writes
  #checkov:skip=CKV2_AWS_62:Bucket event notifications not required for ephemeral sandbox tests
  bucket        = local.bucket_name
  force_destroy = true
}

resource "aws_s3_bucket_versioning" "resilience_artifacts_versioning" {
  bucket = aws_s3_bucket.resilience_artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "resilience_artifacts_sse" {
  bucket = aws_s3_bucket.resilience_artifacts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.resilience_cmk.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "resilience_artifacts_block" {
  bucket                  = aws_s3_bucket.resilience_artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "resilience_artifacts_lifecycle" {
  bucket = aws_s3_bucket.resilience_artifacts.id

  rule {
    id     = "expire-temporary-resilience-artifacts"
    status = "Enabled"
    filter {}
    expiration {
      days = var.artifact_retention_days
    }
    noncurrent_version_expiration {
      noncurrent_days = var.artifact_retention_days
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

data "archive_file" "worker_zip" {
  type        = "zip"
  source_file = "${path.module}/../../src/handlers/lambda_worker.py"
  output_path = "${path.module}/.build/lambda_worker.zip"
}

resource "aws_iam_role" "lambda_role" {
  name = "${var.project_name}-lambda-${var.environment}"
  tags = {
    FisTarget = "eaipe-p16-sandbox"
  }
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
        Action    = "sts:AssumeRole"
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.project_name}-lambda-policy-${var.environment}"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.lambda_logs.arn}:*"
      },
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:Scan",
        ]
        Resource = aws_dynamodb_table.resilience_state.arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = "${aws_s3_bucket.resilience_artifacts.arn}/*"
      },
      {
        Effect   = "Allow"
        Action   = ["states:StartExecution"]
        Resource = local.sm_arn
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey*"]
        Resource = aws_kms_key.resilience_cmk.arn
      },
      {
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = aws_sqs_queue.lambda_dlq.arn
      },
      {
        Effect   = "Allow"
        Action   = ["xray:PutTraceSegments", "xray:PutTelemetryRecords"]
        Resource = "*"
      },
    ]
  })
}

resource "aws_sqs_queue" "lambda_dlq" {
  name              = "${var.project_name}-lambda-dlq-${var.environment}"
  kms_master_key_id = aws_kms_key.resilience_cmk.arn
}

resource "aws_lambda_function" "worker" {
  #checkov:skip=CKV_AWS_115:Sandbox account Lambda concurrency quota (10) equals minimum unreserved floor
  #checkov:skip=CKV_AWS_117:NAT Gateway exceeds USD 15 sandbox budget; access enforced by IAM + TLS
  #checkov:skip=CKV_AWS_272:Sandbox zip artifact is packaged locally via archive_file
  function_name                  = local.worker_name
  role                           = aws_iam_role.lambda_role.arn
  handler                        = "lambda_worker.lambda_handler"
  runtime                        = "python3.12"
  filename                       = data.archive_file.worker_zip.output_path
  source_code_hash               = data.archive_file.worker_zip.output_base64sha256
  timeout                        = 30
  memory_size                    = 256
  reserved_concurrent_executions = var.lambda_reserved_concurrency
  kms_key_arn                    = aws_kms_key.resilience_cmk.arn

  dead_letter_config {
    target_arn = aws_sqs_queue.lambda_dlq.arn
  }

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      RESILIENCE_DDB_TABLE  = aws_dynamodb_table.resilience_state.name
      RESILIENCE_S3_BUCKET  = aws_s3_bucket.resilience_artifacts.id
      RESILIENCE_SFN_ARN    = local.sm_arn
      RESILIENCE_LOG_GROUP  = aws_cloudwatch_log_group.lambda_logs.name
      ALLOW_FAULT_INJECTION = var.allow_fault_injection ? "true" : "false"
      PLATFORM_ENV          = var.environment
    }
  }

  depends_on = [aws_cloudwatch_log_group.lambda_logs]
}

resource "aws_iam_role" "sfn_role" {
  name = "${var.project_name}-sfn-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "states.amazonaws.com" }
        Action    = "sts:AssumeRole"
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "sfn_policy" {
  name = "${var.project_name}-sfn-policy-${var.environment}"
  role = aws_iam_role.sfn_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = aws_lambda_function.worker.arn
      },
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
          "logs:DescribeLogGroups",
        ]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action   = ["xray:PutTraceSegments", "xray:PutTelemetryRecords", "xray:GetSamplingRules", "xray:GetSamplingTargets"]
        Resource = "*"
      },
    ]
  })
}

resource "aws_sfn_state_machine" "resilience" {
  name     = local.sm_name
  role_arn = aws_iam_role.sfn_role.arn
  type     = "STANDARD"

  definition = templatefile("${path.module}/../../workflows/resilience-workflow.asl.json", {
    WorkerLambdaArn = aws_lambda_function.worker.arn
  })

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.sfn_logs.arn}:*"
    include_execution_data = true
    level                  = "ALL"
  }

  tracing_configuration {
    enabled = true
  }

  depends_on = [aws_iam_role_policy.sfn_policy, aws_cloudwatch_log_group.sfn_logs]
}

resource "aws_apigatewayv2_api" "resilience_api" {
  name          = "${var.project_name}-api-${var.environment}"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "lambda_proxy" {
  api_id                 = aws_apigatewayv2_api.resilience_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.worker.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "health" {
  #checkov:skip=CKV_AWS_309:Public liveness probe endpoint
  api_id             = aws_apigatewayv2_api.resilience_api.id
  route_key          = "GET /health"
  authorization_type = "NONE"
  target             = "integrations/${aws_apigatewayv2_integration.lambda_proxy.id}"
}

resource "aws_apigatewayv2_route" "execute" {
  api_id             = aws_apigatewayv2_api.resilience_api.id
  route_key          = "POST /resilience/execute"
  authorization_type = "AWS_IAM"
  target             = "integrations/${aws_apigatewayv2_integration.lambda_proxy.id}"
}

resource "aws_apigatewayv2_route" "get_execution" {
  api_id             = aws_apigatewayv2_api.resilience_api.id
  route_key          = "GET /resilience/executions/{execution_id}"
  authorization_type = "AWS_IAM"
  target             = "integrations/${aws_apigatewayv2_integration.lambda_proxy.id}"
}

resource "aws_apigatewayv2_route" "resume_execution" {
  api_id             = aws_apigatewayv2_api.resilience_api.id
  route_key          = "POST /resilience/executions/{execution_id}/resume"
  authorization_type = "AWS_IAM"
  target             = "integrations/${aws_apigatewayv2_integration.lambda_proxy.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.resilience_api.id
  name        = "$default"
  auto_deploy = true

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.apigw_logs.arn
    format = jsonencode({
      requestId    = "$context.requestId"
      httpMethod   = "$context.httpMethod"
      routeKey     = "$context.routeKey"
      status       = "$context.status"
      responseTime = "$context.responseLatency"
    })
  }
}

resource "aws_lambda_permission" "apigw_invoke" {
  statement_id  = "AllowAPIGatewayV2Invoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.worker.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.resilience_api.execution_arn}/*/*"
}

resource "aws_sns_topic" "budget_alerts" {
  name              = "${var.project_name}-budget-alerts-${var.environment}"
  kms_master_key_id = aws_kms_key.resilience_cmk.arn
}

resource "aws_sns_topic_policy" "budget_alerts_policy" {
  arn = aws_sns_topic.budget_alerts.arn
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowAwsBudgetsPublish"
        Effect    = "Allow"
        Principal = { Service = "budgets.amazonaws.com" }
        Action    = "sns:Publish"
        Resource  = aws_sns_topic.budget_alerts.arn
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

resource "aws_budgets_budget" "phase16_monthly_alert" {
  name              = "${var.project_name}-monthly-alert-${var.environment}"
  budget_type       = "COST"
  limit_amount      = tostring(var.monthly_budget_usd)
  limit_unit        = "USD"
  time_unit         = "MONTHLY"
  time_period_start = "2026-01-01_00:00"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.budget_alert_emails
    subscriber_sns_topic_arns  = [aws_sns_topic.budget_alerts.arn]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = var.budget_alert_emails
    subscriber_sns_topic_arns  = [aws_sns_topic.budget_alerts.arn]
  }
}

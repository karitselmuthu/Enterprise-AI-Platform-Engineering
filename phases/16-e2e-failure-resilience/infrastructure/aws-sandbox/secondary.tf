# Secondary failover stack in ap-southeast-1 (Singapore)

locals {
  sec_azs         = ["${var.secondary_region}a", "${var.secondary_region}b"]
  sec_worker_name = "${var.project_name}-worker-sec-${var.environment}"
  sec_sm_name     = "${var.project_name}-sm-sec-${var.environment}"
  sec_sm_arn      = "arn:aws:states:${var.secondary_region}:${data.aws_caller_identity.current.account_id}:stateMachine:${local.sec_sm_name}"
  sec_table_name  = "${var.project_name}-state-sec-${var.environment}"
  sec_bucket_name = "eaipe-p16-sec-${data.aws_caller_identity.current.account_id}-${var.secondary_region}-${var.environment}"
}

resource "aws_kms_key" "secondary_cmk" {
  provider                = aws.secondary
  description             = "Phase 16 Secondary Failover CMK (${var.secondary_region})"
  deletion_window_in_days = 7
  enable_key_rotation     = true

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EnableRootPermissions"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root" }
        Action    = "kms:*"
        Resource  = "*"
      },
      {
        Sid       = "AllowCloudWatchLogsEncryption"
        Effect    = "Allow"
        Principal = { Service = "logs.${var.secondary_region}.amazonaws.com" }
        Action    = ["kms:Encrypt*", "kms:Decrypt*", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:Describe*"]
        Resource  = "*"
        Condition = {
          ArnLike = {
            "kms:EncryptionContext:aws:logs:arn" = "arn:aws:logs:${var.secondary_region}:${data.aws_caller_identity.current.account_id}:log-group:*"
          }
        }
      },
    ]
  })
}

resource "aws_vpc" "secondary" {
  provider             = aws.secondary
  cidr_block           = "10.17.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name = "${var.project_name}-vpc-sec-${var.environment}"
  }
}

resource "aws_default_security_group" "secondary_default" {
  provider = aws.secondary
  vpc_id   = aws_vpc.secondary.id
}

resource "aws_cloudwatch_log_group" "sec_flow_logs" {
  provider          = aws.secondary
  name              = "/aws/vpc-flow/${var.project_name}-sec-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.secondary_cmk.arn
}

resource "aws_iam_role" "sec_flow_logs_role" {
  provider = aws.secondary
  name     = "${var.project_name}-flowlogs-sec-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "vpc-flow-logs.amazonaws.com" }
        Action    = "sts:AssumeRole"
        Condition = {
          StringEquals = { "aws:SourceAccount" = data.aws_caller_identity.current.account_id }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "sec_flow_logs_policy" {
  provider = aws.secondary
  name     = "${var.project_name}-flowlogs-policy-sec-${var.environment}"
  role     = aws_iam_role.sec_flow_logs_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogGroups", "logs:DescribeLogStreams"]
        Resource = "${aws_cloudwatch_log_group.sec_flow_logs.arn}:*"
      }
    ]
  })
}

resource "aws_flow_log" "secondary_vpc_flow" {
  provider        = aws.secondary
  vpc_id          = aws_vpc.secondary.id
  traffic_type    = "ALL"
  iam_role_arn    = aws_iam_role.sec_flow_logs_role.arn
  log_destination = aws_cloudwatch_log_group.sec_flow_logs.arn
}

resource "aws_subnet" "secondary_private" {
  provider                = aws.secondary
  count                   = 2
  vpc_id                  = aws_vpc.secondary.id
  cidr_block              = cidrsubnet(aws_vpc.secondary.cidr_block, 8, count.index + 1)
  availability_zone       = local.sec_azs[count.index]
  map_public_ip_on_launch = false

  tags = {
    Name = "${var.project_name}-subnet-sec-${count.index + 1}"
  }
}

resource "aws_security_group" "secondary_vpce_sg" {
  provider    = aws.secondary
  name        = "${var.project_name}-vpce-sg-sec-${var.environment}"
  description = "Secondary VPC Interface Endpoint HTTPS ingress from secondary VPC"
  vpc_id      = aws_vpc.secondary.id

  ingress {
    description = "HTTPS from secondary VPC CIDR"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.secondary.cidr_block]
  }

  ingress {
    description = "HTTPS from primary VPC CIDR for DNS health validation"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.primary.cidr_block]
  }

  egress {
    description = "Return traffic inside secondary VPC CIDR"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = [aws_vpc.secondary.cidr_block]
  }
}

resource "aws_vpc_endpoint" "secondary_execute_api" {
  provider            = aws.secondary
  vpc_id              = aws_vpc.secondary.id
  service_name        = "com.amazonaws.${var.secondary_region}.execute-api"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = [aws_subnet.secondary_private[0].id]
  security_group_ids  = [aws_security_group.secondary_vpce_sg.id]
  private_dns_enabled = false
}

data "aws_network_interface" "secondary_vpce_eni" {
  provider = aws.secondary
  id       = tolist(aws_vpc_endpoint.secondary_execute_api.network_interface_ids)[0]
}

resource "aws_cloudwatch_log_group" "sec_lambda_logs" {
  provider          = aws.secondary
  name              = "/aws/lambda/${local.sec_worker_name}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.secondary_cmk.arn
}

resource "aws_cloudwatch_log_group" "sec_sfn_logs" {
  provider          = aws.secondary
  name              = "/aws/vendedlogs/states/${var.project_name}-sec-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.secondary_cmk.arn
}

resource "aws_cloudwatch_log_group" "sec_apigw_logs" {
  provider          = aws.secondary
  name              = "/aws/apigateway/${var.project_name}-sec-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.secondary_cmk.arn
}

resource "aws_dynamodb_table" "sec_resilience_state" {
  provider     = aws.secondary
  name         = local.sec_table_name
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
    kms_key_arn = aws_kms_key.secondary_cmk.arn
  }
}

resource "aws_s3_bucket" "sec_resilience_artifacts" {
  #checkov:skip=CKV_AWS_144:Ephemeral 7d secondary sandbox artifacts
  #checkov:skip=CKV_AWS_18:Ephemeral secondary sandbox bucket; CloudWatch audit logs capture writes
  #checkov:skip=CKV2_AWS_62:Bucket event notifications not required for ephemeral sandbox tests
  provider      = aws.secondary
  bucket        = local.sec_bucket_name
  force_destroy = true
}

resource "aws_s3_bucket_versioning" "sec_versioning" {
  provider = aws.secondary
  bucket   = aws_s3_bucket.sec_resilience_artifacts.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "sec_sse" {
  provider = aws.secondary
  bucket   = aws_s3_bucket.sec_resilience_artifacts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.secondary_cmk.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "sec_public_block" {
  provider                = aws.secondary
  bucket                  = aws_s3_bucket.sec_resilience_artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "sec_lifecycle" {
  provider = aws.secondary
  bucket   = aws_s3_bucket.sec_resilience_artifacts.id

  rule {
    id     = "expire-temporary-secondary-artifacts"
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

resource "aws_sqs_queue" "sec_lambda_dlq" {
  provider          = aws.secondary
  name              = "${var.project_name}-lambda-dlq-sec-${var.environment}"
  kms_master_key_id = aws_kms_key.secondary_cmk.arn
}

resource "aws_iam_role" "sec_lambda_role" {
  provider = aws.secondary
  name     = "${var.project_name}-lambda-sec-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
        Action    = "sts:AssumeRole"
        Condition = {
          StringEquals = { "aws:SourceAccount" = data.aws_caller_identity.current.account_id }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "sec_lambda_policy" {
  provider = aws.secondary
  name     = "${var.project_name}-lambda-policy-sec-${var.environment}"
  role     = aws_iam_role.sec_lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.sec_lambda_logs.arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Scan"]
        Resource = aws_dynamodb_table.sec_resilience_state.arn
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = "${aws_s3_bucket.sec_resilience_artifacts.arn}/*"
      },
      {
        Effect   = "Allow"
        Action   = ["states:StartExecution"]
        Resource = local.sec_sm_arn
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey*"]
        Resource = aws_kms_key.secondary_cmk.arn
      },
      {
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = aws_sqs_queue.sec_lambda_dlq.arn
      },
      {
        Effect   = "Allow"
        Action   = ["xray:PutTraceSegments", "xray:PutTelemetryRecords"]
        Resource = "*"
      },
    ]
  })
}

resource "aws_lambda_function" "sec_worker" {
  #checkov:skip=CKV_AWS_115:Sandbox account Lambda concurrency quota (10) equals minimum unreserved floor
  #checkov:skip=CKV_AWS_117:NAT Gateway exceeds USD 15 sandbox budget; access enforced by IAM + TLS
  #checkov:skip=CKV_AWS_272:Sandbox zip artifact is packaged locally via archive_file
  provider                       = aws.secondary
  function_name                  = local.sec_worker_name
  role                           = aws_iam_role.sec_lambda_role.arn
  handler                        = "lambda_worker.lambda_handler"
  runtime                        = "python3.12"
  filename                       = data.archive_file.worker_zip.output_path
  source_code_hash               = data.archive_file.worker_zip.output_base64sha256
  timeout                        = 30
  memory_size                    = 256
  reserved_concurrent_executions = var.lambda_reserved_concurrency
  kms_key_arn                    = aws_kms_key.secondary_cmk.arn

  dead_letter_config {
    target_arn = aws_sqs_queue.sec_lambda_dlq.arn
  }

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      RESILIENCE_DDB_TABLE  = aws_dynamodb_table.sec_resilience_state.name
      RESILIENCE_S3_BUCKET  = aws_s3_bucket.sec_resilience_artifacts.id
      RESILIENCE_SFN_ARN    = local.sec_sm_arn
      RESILIENCE_LOG_GROUP  = aws_cloudwatch_log_group.sec_lambda_logs.name
      ALLOW_FAULT_INJECTION = var.allow_fault_injection ? "true" : "false"
      PLATFORM_ENV          = var.environment
    }
  }

  depends_on = [aws_cloudwatch_log_group.sec_lambda_logs]
}

resource "aws_iam_role" "sec_sfn_role" {
  provider = aws.secondary
  name     = "${var.project_name}-sfn-sec-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "states.amazonaws.com" }
        Action    = "sts:AssumeRole"
        Condition = {
          StringEquals = { "aws:SourceAccount" = data.aws_caller_identity.current.account_id }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "sec_sfn_policy" {
  provider = aws.secondary
  name     = "${var.project_name}-sfn-policy-sec-${var.environment}"
  role     = aws_iam_role.sec_sfn_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = aws_lambda_function.sec_worker.arn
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

resource "aws_sfn_state_machine" "sec_resilience" {
  provider = aws.secondary
  name     = local.sec_sm_name
  role_arn = aws_iam_role.sec_sfn_role.arn
  type     = "STANDARD"

  definition = templatefile("${path.module}/../../workflows/resilience-workflow.asl.json", {
    WorkerLambdaArn = aws_lambda_function.sec_worker.arn
  })

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.sec_sfn_logs.arn}:*"
    include_execution_data = true
    level                  = "ALL"
  }

  tracing_configuration {
    enabled = true
  }

  depends_on = [aws_iam_role_policy.sec_sfn_policy, aws_cloudwatch_log_group.sec_sfn_logs]
}

resource "aws_apigatewayv2_api" "sec_resilience_api" {
  provider      = aws.secondary
  name          = "${var.project_name}-api-sec-${var.environment}"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "sec_lambda_proxy" {
  provider               = aws.secondary
  api_id                 = aws_apigatewayv2_api.sec_resilience_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.sec_worker.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "sec_health" {
  #checkov:skip=CKV_AWS_309:Public liveness probe endpoint
  provider           = aws.secondary
  api_id             = aws_apigatewayv2_api.sec_resilience_api.id
  route_key          = "GET /health"
  authorization_type = "NONE"
  target             = "integrations/${aws_apigatewayv2_integration.sec_lambda_proxy.id}"
}

resource "aws_apigatewayv2_route" "sec_execute" {
  provider           = aws.secondary
  api_id             = aws_apigatewayv2_api.sec_resilience_api.id
  route_key          = "POST /resilience/execute"
  authorization_type = "AWS_IAM"
  target             = "integrations/${aws_apigatewayv2_integration.sec_lambda_proxy.id}"
}

resource "aws_apigatewayv2_route" "sec_get_execution" {
  provider           = aws.secondary
  api_id             = aws_apigatewayv2_api.sec_resilience_api.id
  route_key          = "GET /resilience/executions/{execution_id}"
  authorization_type = "AWS_IAM"
  target             = "integrations/${aws_apigatewayv2_integration.sec_lambda_proxy.id}"
}

resource "aws_apigatewayv2_route" "sec_resume_execution" {
  provider           = aws.secondary
  api_id             = aws_apigatewayv2_api.sec_resilience_api.id
  route_key          = "POST /resilience/executions/{execution_id}/resume"
  authorization_type = "AWS_IAM"
  target             = "integrations/${aws_apigatewayv2_integration.sec_lambda_proxy.id}"
}

resource "aws_apigatewayv2_stage" "sec_default" {
  provider    = aws.secondary
  api_id      = aws_apigatewayv2_api.sec_resilience_api.id
  name        = "$default"
  auto_deploy = true

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.sec_apigw_logs.arn
    format = jsonencode({
      requestId    = "$context.requestId"
      httpMethod   = "$context.httpMethod"
      routeKey     = "$context.routeKey"
      status       = "$context.status"
      responseTime = "$context.responseLatency"
    })
  }
}

resource "aws_lambda_permission" "sec_apigw_invoke" {
  provider      = aws.secondary
  statement_id  = "AllowAPIGatewayV2InvokeSec"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.sec_worker.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.sec_resilience_api.execution_arn}/*/*"
}

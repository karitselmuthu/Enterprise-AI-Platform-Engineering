# Primary VPC + VPC Probe + Route 53 Private Hosted Zone Failover + AWS FIS Templates (ap-south-1)

locals {
  primary_azs = ["${var.aws_region}a", "${var.aws_region}b"]
}

resource "aws_vpc" "primary" {
  cidr_block           = "10.16.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name = "${var.project_name}-vpc-primary-${var.environment}"
  }
}

resource "aws_default_security_group" "primary_default" {
  vpc_id = aws_vpc.primary.id
}

resource "aws_cloudwatch_log_group" "primary_flow_logs" {
  name              = "/aws/vpc-flow/${var.project_name}-primary-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.resilience_cmk.arn
}

resource "aws_iam_role" "primary_flow_logs_role" {
  name = "${var.project_name}-flowlogs-pri-${var.environment}"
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

resource "aws_iam_role_policy" "primary_flow_logs_policy" {
  name = "${var.project_name}-flowlogs-policy-pri-${var.environment}"
  role = aws_iam_role.primary_flow_logs_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogGroups", "logs:DescribeLogStreams"]
        Resource = "${aws_cloudwatch_log_group.primary_flow_logs.arn}:*"
      }
    ]
  })
}

resource "aws_flow_log" "primary_vpc_flow" {
  vpc_id          = aws_vpc.primary.id
  traffic_type    = "ALL"
  iam_role_arn    = aws_iam_role.primary_flow_logs_role.arn
  log_destination = aws_cloudwatch_log_group.primary_flow_logs.arn
}

resource "aws_route_table" "primary_private" {
  vpc_id = aws_vpc.primary.id
  tags = {
    Name = "${var.project_name}-rt-primary-${var.environment}"
  }
}

resource "aws_subnet" "primary_private" {
  count                   = 2
  vpc_id                  = aws_vpc.primary.id
  cidr_block              = cidrsubnet(aws_vpc.primary.cidr_block, 8, count.index + 1)
  availability_zone       = local.primary_azs[count.index]
  map_public_ip_on_launch = false

  tags = {
    Name      = "${var.project_name}-subnet-pri-${count.index + 1}"
    FisTarget = "eaipe-p16-sandbox"
  }
}

resource "aws_route_table_association" "primary_private_assoc" {
  count          = 2
  subnet_id      = aws_subnet.primary_private[count.index].id
  route_table_id = aws_route_table.primary_private.id
}

resource "aws_vpc_endpoint" "primary_s3_gateway" {
  vpc_id            = aws_vpc.primary.id
  service_name      = "com.amazonaws.${var.aws_region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [aws_route_table.primary_private.id]
}

resource "aws_security_group" "primary_vpce_sg" {
  name        = "${var.project_name}-vpce-sg-pri-${var.environment}"
  description = "Primary VPC Interface Endpoint & Probe SG"
  vpc_id      = aws_vpc.primary.id

  ingress {
    description = "HTTPS from primary VPC CIDR"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.primary.cidr_block]
  }

  egress {
    description = "Internal VPC HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.primary.cidr_block]
  }
}

resource "aws_security_group" "primary_probe_sg" {
  name        = "${var.project_name}-probe-sg-pri-${var.environment}"
  description = "VPC Probe Lambda egress strictly to VPC CIDR and S3 Gateway prefix list"
  vpc_id      = aws_vpc.primary.id

  egress {
    description = "DNS UDP to VPC Resolver"
    from_port   = 53
    to_port     = 53
    protocol    = "udp"
    cidr_blocks = [aws_vpc.primary.cidr_block]
  }

  egress {
    description = "HTTPS to VPC Interface Endpoints"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [aws_vpc.primary.cidr_block]
  }

  egress {
    description     = "HTTPS to S3 Gateway VPC Endpoint prefix list"
    from_port       = 443
    to_port         = 443
    protocol        = "tcp"
    prefix_list_ids = [aws_vpc_endpoint.primary_s3_gateway.prefix_list_id]
  }
}

resource "aws_vpc_endpoint" "primary_execute_api" {
  vpc_id              = aws_vpc.primary.id
  service_name        = "com.amazonaws.${var.aws_region}.execute-api"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = [aws_subnet.primary_private[0].id]
  security_group_ids  = [aws_security_group.primary_vpce_sg.id]
  private_dns_enabled = false

  tags = {
    Name      = "${var.project_name}-primary-execute-api-vpce-${var.environment}"
    FisTarget = "eaipe-p16-sandbox"
  }
}

data "aws_network_interface" "primary_vpce_eni" {
  id = tolist(aws_vpc_endpoint.primary_execute_api.network_interface_ids)[0]
}

# CloudWatch Alarms for Route 53 Private Health Check + FIS Stop Condition
resource "aws_cloudwatch_metric_alarm" "primary_endpoint_health" {
  alarm_name          = "${var.project_name}-primary-health-alarm-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "PrimaryEndpointUnhealthy"
  namespace           = "EAIPE/P16"
  period              = 60
  statistic           = "Maximum"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  alarm_description   = "Triggers Route 53 Private Hosted Zone failover to ap-southeast-1."
}

resource "aws_cloudwatch_metric_alarm" "secondary_endpoint_health" {
  provider            = aws.secondary
  alarm_name          = "${var.project_name}-secondary-health-alarm-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "SecondaryEndpointUnhealthy"
  namespace           = "EAIPE/P16"
  period              = 60
  statistic           = "Maximum"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  alarm_description   = "Marks secondary ap-southeast-1 endpoint unhealthy for dual-unhealthy Route 53 drills."
}

resource "aws_cloudwatch_metric_alarm" "fis_stop_alarm" {
  alarm_name          = "${var.project_name}-fis-stop-alarm-${var.environment}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "FisEmergencyStop"
  namespace           = "EAIPE/P16"
  period              = 60
  statistic           = "Maximum"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  alarm_description   = "Stops running AWS FIS experiments when breached."
}

# Route 53 Private Hosted Zone Failover (dedicated internal test zone, no public domain)
resource "aws_route53_health_check" "primary_private" {
  type                            = "CLOUDWATCH_METRIC"
  cloudwatch_alarm_name           = aws_cloudwatch_metric_alarm.primary_endpoint_health.alarm_name
  cloudwatch_alarm_region         = var.aws_region
  insufficient_data_health_status = "Healthy"

  tags = {
    Name = "${var.project_name}-r53-hc-${var.environment}"
  }
}

resource "aws_route53_health_check" "secondary_private" {
  type                            = "CLOUDWATCH_METRIC"
  cloudwatch_alarm_name           = aws_cloudwatch_metric_alarm.secondary_endpoint_health.alarm_name
  cloudwatch_alarm_region         = var.secondary_region
  insufficient_data_health_status = "Healthy"

  tags = {
    Name = "${var.project_name}-r53-sec-hc-${var.environment}"
  }
}

resource "aws_route53_zone" "private" {
  name = "eaipe-p16.internal"

  vpc {
    vpc_id     = aws_vpc.primary.id
    vpc_region = var.aws_region
  }

  vpc {
    vpc_id     = aws_vpc.secondary.id
    vpc_region = var.secondary_region
  }
}

resource "aws_route53_record" "api_primary" {
  #checkov:skip=CKV2_AWS_23:Private failover record targets Interface VPC Endpoint ENI IP resolved dynamically
  zone_id        = aws_route53_zone.private.zone_id
  name           = "api.eaipe-p16.internal"
  type           = "A"
  ttl            = 5
  set_identifier = "primary-${var.aws_region}"

  failover_routing_policy {
    type = "PRIMARY"
  }

  health_check_id = aws_route53_health_check.primary_private.id
  records         = [data.aws_network_interface.primary_vpce_eni.private_ip]
}

resource "aws_route53_record" "api_secondary" {
  #checkov:skip=CKV2_AWS_23:Private failover record targets Interface VPC Endpoint ENI IP resolved dynamically
  zone_id        = aws_route53_zone.private.zone_id
  name           = "api.eaipe-p16.internal"
  type           = "A"
  ttl            = 5
  set_identifier = "secondary-${var.secondary_region}"

  failover_routing_policy {
    type = "SECONDARY"
  }

  health_check_id = aws_route53_health_check.secondary_private.id
  records         = [data.aws_network_interface.secondary_vpce_eni.private_ip]
}

# VPC-attached Lambda DNS & Private Endpoint Probe
data "archive_file" "probe_zip" {
  type        = "zip"
  source_file = "${path.module}/../../src/handlers/vpc_dns_probe.py"
  output_path = "${path.module}/.build/vpc_dns_probe.zip"
}

resource "aws_cloudwatch_log_group" "probe_logs" {
  name              = "/aws/lambda/${var.project_name}-dns-probe-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.resilience_cmk.arn
}

resource "aws_iam_role" "probe_role" {
  name = "${var.project_name}-probe-role-${var.environment}"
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

resource "aws_iam_role_policy" "probe_policy" {
  #checkov:skip=CKV_AWS_290:Lambda VPC ENI lifecycle (AWSLambdaVPCAccessExecutionRole pattern) requires EC2 ENI permissions
  #checkov:skip=CKV_AWS_355:ec2:DescribeNetworkInterfaces and xray require Resource=* per AWS IAM specification
  name = "${var.project_name}-probe-policy-${var.environment}"
  role = aws_iam_role.probe_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.probe_logs.arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["ec2:CreateNetworkInterface", "ec2:DescribeNetworkInterfaces", "ec2:DeleteNetworkInterface"]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = aws_s3_bucket.resilience_artifacts.arn
      },
      {
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = aws_sqs_queue.lambda_dlq.arn
      },
      {
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey*"]
        Resource = aws_kms_key.resilience_cmk.arn
      },
      {
        Effect   = "Allow"
        Action   = ["xray:PutTraceSegments", "xray:PutTelemetryRecords"]
        Resource = "*"
      },
    ]
  })
}

resource "aws_lambda_function" "dns_probe" {
  #checkov:skip=CKV_AWS_115:Sandbox account concurrency quota equals unreserved minimum
  #checkov:skip=CKV_AWS_272:Sandbox zip artifact built locally via archive_file
  function_name                  = "${var.project_name}-dns-probe-${var.environment}"
  role                           = aws_iam_role.probe_role.arn
  handler                        = "vpc_dns_probe.lambda_handler"
  runtime                        = "python3.12"
  filename                       = data.archive_file.probe_zip.output_path
  source_code_hash               = data.archive_file.probe_zip.output_base64sha256
  timeout                        = 15
  memory_size                    = 128
  reserved_concurrent_executions = var.lambda_reserved_concurrency
  kms_key_arn                    = aws_kms_key.resilience_cmk.arn

  vpc_config {
    subnet_ids         = [aws_subnet.primary_private[0].id, aws_subnet.primary_private[1].id]
    security_group_ids = [aws_security_group.primary_probe_sg.id]
  }

  dead_letter_config {
    target_arn = aws_sqs_queue.lambda_dlq.arn
  }

  tracing_config {
    mode = "Active"
  }

  environment {
    variables = {
      PRIVATE_API_FQDN     = "api.eaipe-p16.internal"
      RESILIENCE_S3_BUCKET = aws_s3_bucket.resilience_artifacts.id
      PRIMARY_PRIVATE_IP   = data.aws_network_interface.primary_vpce_eni.private_ip
      SECONDARY_PRIVATE_IP = data.aws_network_interface.secondary_vpce_eni.private_ip
    }
  }

  depends_on = [aws_cloudwatch_log_group.probe_logs, aws_iam_role_policy.probe_policy]
}

# Controlled AWS FIS Experiment Templates (sandbox-tagged targets + CloudWatch Stop Alarm)
resource "aws_cloudwatch_log_group" "fis_logs" {
  name              = "/aws/fis/${var.project_name}-${var.environment}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.resilience_cmk.arn
}

resource "aws_iam_role" "fis_role" {
  name = "${var.project_name}-fis-role-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "fis.amazonaws.com" }
        Action    = "sts:AssumeRole"
        Condition = {
          StringEquals = { "aws:SourceAccount" = data.aws_caller_identity.current.account_id }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "fis_policy" {
  #checkov:skip=CKV_AWS_290:FIS NACL/VPC fault disruption requires EC2 network actions
  #checkov:skip=CKV_AWS_355:FIS experiment log delivery and tag resolution use AWS wildcard scope
  name = "${var.project_name}-fis-policy-${var.environment}"
  role = aws_iam_role.fis_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "iam:GetRole",
          "iam:ListRoles",
          "ec2:DescribeSubnets",
          "ec2:DescribeVpcs",
          "ec2:DescribeVpcEndpoints",
          "ec2:ModifyVpcEndpoint",
          "ec2:DescribeSecurityGroups",
          "ec2:CreateSecurityGroup",
          "ec2:DeleteSecurityGroup",
          "ec2:AuthorizeSecurityGroupIngress",
          "ec2:AuthorizeSecurityGroupEgress",
          "ec2:RevokeSecurityGroupIngress",
          "ec2:RevokeSecurityGroupEgress",
          "ec2:DescribeNetworkAcls",
          "ec2:DescribeManagedPrefixLists",
          "ec2:CreateNetworkAcl",
          "ec2:CreateNetworkAclEntry",
          "ec2:DeleteNetworkAcl",
          "ec2:DeleteNetworkAclEntry",
          "ec2:ReplaceNetworkAclAssociation",
          "ec2:CreateTags",
          "ec2:DeleteTags",
          "cloudwatch:DescribeAlarms",
          "logs:CreateLogDelivery",
          "logs:PutResourcePolicy",
          "logs:DescribeResourcePolicies",
          "logs:DescribeLogGroups",
          "tag:GetResources",
        ]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action   = ["fis:InjectApiUnavailableError", "fis:InjectApiInternalError"]
        Resource = "*"
      },
    ]
  })
}

resource "aws_fis_experiment_template" "vpce_disrupt" {
  description = "Phase 16 FIS: Disrupt PrivateLink execute-api VPC Endpoint on sandbox-tagged VPCE"
  role_arn    = aws_iam_role.fis_role.arn

  stop_condition {
    source = "aws:cloudwatch:alarm"
    value  = aws_cloudwatch_metric_alarm.fis_stop_alarm.arn
  }

  action {
    name      = "disrupt-primary-vpce"
    action_id = "aws:network:disrupt-vpc-endpoint"

    parameter {
      key   = "duration"
      value = "PT2M"
    }

    target {
      key   = "VPCEndpoints"
      value = "SandboxPrimaryVPCE"
    }
  }

  target {
    name           = "SandboxPrimaryVPCE"
    resource_type  = "aws:ec2:vpc-endpoint"
    selection_mode = "ALL"

    resource_tag {
      key   = "FisTarget"
      value = "eaipe-p16-sandbox"
    }
    resource_tag {
      key   = "Environment"
      value = var.environment
    }
  }

  log_configuration {
    log_schema_version = 2
    cloudwatch_logs_configuration {
      log_group_arn = "${aws_cloudwatch_log_group.fis_logs.arn}:*"
    }
  }

  tags = {
    Name = "${var.project_name}-fis-vpce-disrupt-${var.environment}"
  }

  depends_on = [aws_iam_role_policy.fis_policy, aws_cloudwatch_log_group.fis_logs]
}

resource "aws_fis_experiment_template" "subnet_s3_disrupt" {
  description = "Phase 16 FIS: Disrupt S3 Gateway connectivity on sandbox-tagged primary subnets"
  role_arn    = aws_iam_role.fis_role.arn

  stop_condition {
    source = "aws:cloudwatch:alarm"
    value  = aws_cloudwatch_metric_alarm.fis_stop_alarm.arn
  }

  action {
    name      = "disrupt-subnet-s3"
    action_id = "aws:network:disrupt-connectivity"

    parameter {
      key   = "scope"
      value = "s3"
    }
    parameter {
      key   = "duration"
      value = "PT2M"
    }

    target {
      key   = "Subnets"
      value = "SandboxPrimarySubnets"
    }
  }

  target {
    name           = "SandboxPrimarySubnets"
    resource_type  = "aws:ec2:subnet"
    selection_mode = "ALL"

    resource_tag {
      key   = "FisTarget"
      value = "eaipe-p16-sandbox"
    }
    resource_tag {
      key   = "Environment"
      value = var.environment
    }
  }

  log_configuration {
    log_schema_version = 2
    cloudwatch_logs_configuration {
      log_group_arn = "${aws_cloudwatch_log_group.fis_logs.arn}:*"
    }
  }

  tags = {
    Name = "${var.project_name}-fis-subnet-disrupt-${var.environment}"
  }

  depends_on = [aws_iam_role_policy.fis_policy, aws_cloudwatch_log_group.fis_logs]
}

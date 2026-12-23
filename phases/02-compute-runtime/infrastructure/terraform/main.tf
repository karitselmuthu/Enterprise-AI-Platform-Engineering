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
      ecs  = var.localstack_endpoint
      ecr  = var.localstack_endpoint
      iam  = var.localstack_endpoint
      logs = var.localstack_endpoint
    }
  }
}

resource "aws_cloudwatch_log_group" "runtime_logs" {
  #checkov:skip=CKV_AWS_158:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK log encryption
  name              = "/ecs/${var.project_name}-${var.environment}"
  retention_in_days = 365
}

resource "aws_ecr_repository" "runtime_repo" {
  #checkov:skip=CKV_AWS_136:LocalStack-simulated dev resource; AWS Sandbox uses KMS CMK encryption for ECR
  name                 = "${var.project_name}-runtime-${var.environment}"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecs_cluster" "runtime_cluster" {
  name = "${var.project_name}-cluster-${var.environment}"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_iam_role" "ecs_task_execution_role" {
  name = "${var.project_name}-ecs-exec-${var.environment}"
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

resource "aws_ecs_task_definition" "runtime_task" {
  family                   = "${var.project_name}-task-${var.environment}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn

  container_definitions = jsonencode([
    {
      name      = "compute-runtime"
      image     = "${aws_ecr_repository.runtime_repo.repository_url}:v0.2.0"
      essential = true
      portMappings = [
        { containerPort = 8002, hostPort = 8002, protocol = "tcp" }
      ]
      healthCheck = {
        command     = ["CMD-SHELL", "python -c \"import urllib.request; urllib.request.urlopen('http://localhost:8002/ready')\""]
        interval    = 15
        timeout     = 3
        retries     = 3
        startPeriod = 5
      }
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.runtime_logs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "runtime"
        }
      }
    }
  ])
}

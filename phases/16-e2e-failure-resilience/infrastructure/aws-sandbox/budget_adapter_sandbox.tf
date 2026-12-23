# PRR-03 Narrowly Scoped AWS Budget Action + Protected Cleanup Path + Temporary P04/P05 Adapter Verification

resource "aws_iam_role" "budget_action_role" {
  name = "${var.project_name}-budget-action-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "budgets.amazonaws.com" }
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

resource "aws_iam_role" "sandbox_provisioner_role" {
  name = "${var.project_name}-provisioner-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root" }
        Action    = "sts:AssumeRole"
      }
    ]
  })
}

resource "aws_iam_role_policy" "sandbox_provisioner_base" {
  #checkov:skip=CKV_AWS_290:Scoped provisioner role simulated for PRR-03 budget action verification
  #checkov:skip=CKV_AWS_355:Simulation target actions span compute/storage creation
  name = "${var.project_name}-provisioner-base-${var.environment}"
  role = aws_iam_role.sandbox_provisioner_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:CreateFunction",
          "lambda:DeleteFunction",
          "states:CreateStateMachine",
          "states:DeleteStateMachine",
          "dynamodb:CreateTable",
          "dynamodb:DeleteTable",
          "s3:CreateBucket",
          "s3:DeleteBucket",
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role" "sandbox_cleanup_role" {
  name = "${var.project_name}-cleanup-${var.environment}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root" }
        Action    = "sts:AssumeRole"
      }
    ]
  })
}

resource "aws_iam_role_policy" "sandbox_cleanup_base" {
  #checkov:skip=CKV_AWS_290:Dedicated teardown role exempt from Budget Action deny policy
  #checkov:skip=CKV_AWS_355:Cleanup operations target dynamic ephemeral sandbox ARNs
  name = "${var.project_name}-cleanup-base-${var.environment}"
  role = aws_iam_role.sandbox_cleanup_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:DeleteFunction",
          "states:DeleteStateMachine",
          "dynamodb:DeleteTable",
          "s3:DeleteBucket",
          "ec2:DeleteVpc",
          "ec2:DeleteSubnet",
          "ec2:DeleteVpcEndpoints",
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_policy" "budget_deny_new_compute" {
  name        = "${var.project_name}-budget-deny-create-${var.environment}"
  description = "PRR-03 narrowly scoped deny policy blocking new resource creation while preserving teardown"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "DenyNewComputeAndStorageCreation"
        Effect = "Deny"
        Action = [
          "ec2:RunInstances",
          "lambda:CreateFunction",
          "states:CreateStateMachine",
          "dynamodb:CreateTable",
          "s3:CreateBucket",
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy" "budget_action_exec" {
  name = "${var.project_name}-budget-action-exec-${var.environment}"
  role = aws_iam_role.budget_action_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "iam:AttachRolePolicy",
          "iam:DetachRolePolicy",
        ]
        Resource = aws_iam_role.sandbox_provisioner_role.arn
      },
      {
        Effect   = "Allow"
        Action   = ["budgets:ExecuteBudgetAction"]
        Resource = "arn:aws:budgets::${data.aws_caller_identity.current.account_id}:budget/*"
      },
    ]
  })
}

resource "aws_budgets_budget_action" "phase16_cost_guard" {
  budget_name        = aws_budgets_budget.phase16_monthly_alert.name
  action_type        = "APPLY_IAM_POLICY"
  approval_model     = "AUTOMATIC"
  notification_type  = "ACTUAL"
  execution_role_arn = aws_iam_role.budget_action_role.arn

  action_threshold {
    action_threshold_type  = "PERCENTAGE"
    action_threshold_value = 100
  }

  definition {
    iam_action_definition {
      policy_arn = aws_iam_policy.budget_deny_new_compute.arn
      roles      = [aws_iam_role.sandbox_provisioner_role.name]
    }
  }

  subscriber {
    address           = aws_sns_topic.budget_alerts.arn
    subscription_type = "SNS"
  }

  depends_on = [aws_iam_role_policy.budget_action_exec, aws_sns_topic_policy.budget_alerts_policy]
}

# Temporary Phase 04 & Phase 05 Sandbox Verification Resources (destroyed cleanly with Phase 16)
resource "aws_dynamodb_table" "phase04_state_sandbox" {
  name         = "eaipe-phase04-state-${var.environment}"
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
    enabled     = true
    kms_key_arn = aws_kms_key.resilience_cmk.arn
  }
}

resource "aws_sqs_queue" "phase05_dlq_sandbox" {
  name              = "eaipe-phase05-events-dlq-${var.environment}"
  kms_master_key_id = aws_kms_key.resilience_cmk.arn
}

resource "aws_sqs_queue" "phase05_events_sandbox" {
  name                       = "eaipe-phase05-events-${var.environment}"
  visibility_timeout_seconds = 5
  kms_master_key_id          = aws_kms_key.resilience_cmk.arn

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.phase05_dlq_sandbox.arn
    maxReceiveCount     = 3
  })
}

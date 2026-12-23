variable "aws_region" {
  description = "Target AWS region for Phase 15 AWS Sandbox validation."
  type        = string
  default     = "ap-south-1"

  validation {
    condition     = var.aws_region == "ap-south-1"
    error_message = "Phase 15 AWS Sandbox is pinned to ap-south-1 (Mumbai)."
  }
}

variable "aws_profile" {
  description = "Optional AWS CLI profile name; null uses active ambient CLI session/profile."
  type        = string
  default     = null
}

variable "environment" {
  description = "Deployment environment label."
  type        = string
  default     = "sandbox"
}

variable "project_name" {
  description = "Short resource prefix (kept compact so global S3 bucket name stays <= 63 chars)."
  type        = string
  default     = "eaipe-p15-sdlc"
}

variable "artifact_retention_days" {
  description = "Days before temporary build/evaluation artifacts expire from S3."
  type        = number
  default     = 7
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period (days)."
  type        = number
  default     = 365
}

variable "monthly_budget_usd" {
  description = "Monthly AWS Budget alert target in USD."
  type        = number
  default     = 15
}

variable "budget_alert_emails" {
  description = "Optional email subscribers for AWS Budgets alert (supplied locally, never committed)."
  type        = list(string)
  default     = []
}

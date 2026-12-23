variable "aws_region" {
  description = "Primary AWS region for Phase 16 AWS Sandbox validation."
  type        = string
  default     = "ap-south-1"

  validation {
    condition     = var.aws_region == "ap-south-1"
    error_message = "Phase 16 Primary AWS Sandbox is pinned to ap-south-1 (Mumbai)."
  }
}

variable "secondary_region" {
  description = "Secondary failover AWS region for Phase 16 resilience validation."
  type        = string
  default     = "ap-southeast-1"

  validation {
    condition     = var.secondary_region == "ap-southeast-1"
    error_message = "Phase 16 Secondary Failover Sandbox is pinned to ap-southeast-1 (Singapore)."
  }
}

variable "aws_profile" {
  description = "Optional AWS CLI profile name; null uses active ambient CLI session."
  type        = string
  default     = null
}

variable "environment" {
  description = "Deployment environment label."
  type        = string
  default     = "sandbox"
}

variable "project_name" {
  description = "Short resource prefix keeping bucket names <= 63 chars."
  type        = string
  default     = "eaipe-p16-resilience"
}

variable "allow_fault_injection" {
  description = "Enable controlled synthetic fault scenarios inside temporary sandbox only."
  type        = bool
  default     = true
}

variable "artifact_retention_days" {
  description = "Days before temporary S3 artifacts expire."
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
  description = "Optional email subscribers for AWS Budgets alert (never committed)."
  type        = list(string)
  default     = []
}

variable "lambda_reserved_concurrency" {
  description = "Reserved concurrent executions per Lambda (-1 unreserved when account quota <= 10; set >= 2 after PRR-02 quota increase)."
  type        = number
  default     = -1

  validation {
    condition     = var.lambda_reserved_concurrency == -1 || var.lambda_reserved_concurrency >= 1
    error_message = "lambda_reserved_concurrency must be -1 or >= 1."
  }
}

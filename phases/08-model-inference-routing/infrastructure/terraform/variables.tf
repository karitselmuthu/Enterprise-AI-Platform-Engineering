variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "eaipe-phase08"
}

variable "environment" {
  type    = string
  default = "local"
}

variable "use_localstack" {
  type    = bool
  default = true
}

variable "localstack_endpoint" {
  type    = string
  default = "http://localhost:4566"
}

variable "rag_qa_primary_model" {
  type    = string
  default = "balanced-std"
}

variable "reasoning_primary_model" {
  type    = string
  default = "reasoning-pro"
}

variable "bedrock_foundation_model_ids" {
  description = "Bedrock foundation model IDs permitted for direct invocation or cross-region inference profile backing"
  type        = list(string)
  default = [
    "amazon.nova-micro-v1:0",
    "anthropic.claude-3-5-haiku-20241022-v1:0",
    "anthropic.claude-haiku-4-5-20251001-v1:0",
    "anthropic.claude-3-5-sonnet-20241022-v2:0",
    "anthropic.claude-sonnet-4-20250514-v1:0",
    "anthropic.claude-sonnet-4-6",
  ]
}

variable "bedrock_inference_profile_ids" {
  description = "Optional explicit Bedrock inference profile IDs; when empty, defaults to <geo>.<model> matching var.aws_region"
  type        = list(string)
  default     = []
}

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

variable "bedrock_inference_profile_ids" {
  type = list(string)
  default = [
    "apac.amazon.nova-micro-v1:0",
    "apac.anthropic.claude-3-5-haiku-20241022-v1:0"
  ]
}

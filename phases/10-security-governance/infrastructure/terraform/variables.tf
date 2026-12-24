variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "eaipe-phase10"
}

variable "environment" {
  type    = string
  default = "local"
}

variable "kms_key_alias" {
  type    = string
  default = "alias/eaipe-phase10-cmk"
}

variable "secret_prefix" {
  type    = string
  default = "/eaipe/phase10"
}

variable "use_localstack" {
  type    = bool
  default = true
}

variable "localstack_endpoint" {
  type    = string
  default = "http://localhost:4566"
}

variable "enable_bedrock_guardrail" {
  type        = bool
  default     = false
  description = "Create the Bedrock guardrail. Needs a real AWS account."
}

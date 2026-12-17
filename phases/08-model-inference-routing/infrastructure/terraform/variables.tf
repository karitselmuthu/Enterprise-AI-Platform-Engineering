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

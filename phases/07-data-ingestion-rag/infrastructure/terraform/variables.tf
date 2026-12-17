variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "eaipe-phase07"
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

variable "enable_aws_opensearch" {
  type    = bool
  default = false
}

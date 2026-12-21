variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "account_id" {
  type    = string
  default = "000000000000"
}

variable "project_name" {
  type    = string
  default = "eaipe-phase09"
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

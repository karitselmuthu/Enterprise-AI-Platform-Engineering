variable "environment" {
  type    = string
  default = "local"
}

variable "project_name" {
  type    = string
  default = "eaipe-phase15-sdlc"
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "use_localstack" {
  type    = bool
  default = true
}

variable "localstack_endpoint" {
  type    = string
  default = "http://localhost:4566"
}

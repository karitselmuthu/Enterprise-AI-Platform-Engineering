terraform {
  required_version = ">= 1.6.0"
}

variable "environment" {
  type    = string
  default = "local"
}

output "phase" {
  value = "12-reliability-disaster-recovery"
}

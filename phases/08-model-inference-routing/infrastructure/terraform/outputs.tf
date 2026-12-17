output "phase" {
  value = "08-model-inference-routing"
}

output "ssm_rag_qa_route_param" {
  value = aws_ssm_parameter.rag_qa_primary_route.name
}

output "inference_log_group" {
  value = aws_cloudwatch_log_group.inference_logs.name
}

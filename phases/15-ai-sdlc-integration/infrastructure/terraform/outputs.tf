output "phase" {
  value = "15-ai-sdlc-integration"
}

output "codebuild_project_name" {
  value = aws_codebuild_project.gate_f_build.name
}

output "artifacts_bucket" {
  value = aws_s3_bucket.sdlc_artifacts.id
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.sdlc_logs.name
}

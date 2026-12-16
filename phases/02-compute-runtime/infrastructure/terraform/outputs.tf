output "phase" {
  value = "02-compute-runtime"
}

output "ecs_cluster_arn" {
  value = aws_ecs_cluster.runtime_cluster.arn
}

output "ecr_repository_url" {
  value = aws_ecr_repository.runtime_repo.repository_url
}

output "task_definition_arn" {
  value = aws_ecs_task_definition.runtime_task.arn
}

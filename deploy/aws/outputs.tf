output "url" {
  value = "https://${var.domain_name}"
}

output "load_balancer_dns_name" {
  description = "Point domain_name here (CNAME/alias) when DNS is not in Route 53."
  value       = aws_lb.app.dns_name
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "github_variables" {
  description = "Set these as GitHub repository variables (Settings → Secrets and variables → Actions → Variables)."
  value = {
    AWS_REGION          = var.region
    AWS_DEPLOY_ROLE_ARN = aws_iam_role.github_deploy.arn
    AWS_ECR_REPOSITORY  = aws_ecr_repository.app.name
    AWS_ECS_CLUSTER     = aws_ecs_cluster.main.name
    AWS_ECS_SERVICE     = aws_ecs_service.app.name
    AWS_TASK_FAMILY     = aws_ecs_task_definition.app.family
  }
}

output "migration_task" {
  description = "Network settings for a one-off migration task (docs/DEPLOYMENT.md)."
  value = {
    cluster         = aws_ecs_cluster.main.name
    task_definition = aws_ecs_task_definition.app.family
    subnets         = aws_subnet.private[*].id
    security_group  = aws_security_group.app.id
  }
}

output "database_secret_arn" {
  value = aws_db_instance.main.master_user_secret[0].secret_arn
}

output "url" {
  value = "https://${var.domain_name}"
}

output "load_balancer_dns_name" {
  description = "Point domain_name here (CNAME/alias) when DNS is not in Route 53."
  value       = aws_lb.app.dns_name
}

output "github_environment_variables" {
  description = "Set these as variables of the GitHub environment named after this stage (Settings → Environments → <stage>)."
  value = {
    AWS_REGION          = data.aws_region.current.name
    AWS_DEPLOY_ROLE_ARN = aws_iam_role.github_deploy.arn
    AWS_ECS_CLUSTER     = aws_ecs_cluster.main.name
    AWS_ECS_SERVICE     = aws_ecs_service.app.name
    AWS_TASK_FAMILY     = aws_ecs_task_definition.app.family
    APP_URL             = "https://${var.domain_name}"
    EDGE_SIGN_IN        = var.cognito_sign_in ? "cognito" : "none"
    # The smoke check requires the sign-in redirect to go to exactly this pool domain and client (Codex review R-43).
    COGNITO_DOMAIN    = var.cognito_sign_in ? "${aws_cognito_user_pool_domain.main[0].domain}.auth.${data.aws_region.current.name}.amazoncognito.com" : ""
    COGNITO_CLIENT_ID = var.cognito_sign_in ? aws_cognito_user_pool_client.alb[0].id : ""
  }
}

output "migration_task" {
  description = "Network settings for a one-off task such as a migration or restore check (docs/DEPLOYMENT.md)."
  value = {
    cluster          = aws_ecs_cluster.main.name
    task_definition  = aws_ecs_task_definition.app.family
    subnets          = local.task_subnets
    security_group   = aws_security_group.app.id
    assign_public_ip = var.nat_gateway ? "DISABLED" : "ENABLED"
  }
}

output "database" {
  description = "Connection settings (no password) for a one-off restore task (deploy/aws/cutover)."
  value = {
    host       = aws_db_instance.main.address
    port       = aws_db_instance.main.port
    name       = aws_db_instance.main.db_name
    username   = aws_db_instance.main.username
    secret_arn = aws_db_instance.main.master_user_secret[0].secret_arn
  }
}

output "database_secret_arn" {
  value = aws_db_instance.main.master_user_secret[0].secret_arn
}

output "cognito_user_pool_id" {
  description = "Invite users here (admin-created only); null without cognito_sign_in."
  value       = var.cognito_sign_in ? aws_cognito_user_pool.main[0].id : null
}

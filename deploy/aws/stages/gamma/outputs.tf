output "url" {
  value = module.stage.url
}

output "load_balancer_dns_name" {
  value = module.stage.load_balancer_dns_name
}

output "github_environment_variables" {
  description = "Set as variables of the GitHub environment named after this stage."
  value       = module.stage.github_environment_variables
}

output "migration_task" {
  value = module.stage.migration_task
}

output "database" {
  value = module.stage.database
}

output "database_secret_arn" {
  value = module.stage.database_secret_arn
}

output "cognito_user_pool_id" {
  value = module.stage.cognito_user_pool_id
}

output "admin_bootstrap" {
  value = module.stage.admin_bootstrap
}

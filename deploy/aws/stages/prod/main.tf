# prod: the production stage. Deploys only an image gamma accepted, after a required reviewer approves the GitHub environment
# "prod". Multi-zone database with 14-day backups. Not stood up until PE qualification and the firm-access decisions (P-1–P-4,
# docs/FIRM_ACCESS_DESIGN.md) are settled; the Cognito sign-in stays on until then.
locals {
  stage = {
    environment              = "prod"
    vpc_cidr                 = "10.40.0.0/16"
    workspace_name           = "FFS Workbench"
    nat_gateway              = true
    app_count                = 2
    app_max_count            = 4
    app_cpu                  = 1024
    app_memory               = 2048
    db_instance_class        = "db.t4g.small"
    db_multi_az              = true
    db_backup_retention_days = 14
    db_performance_insights  = true
    log_retention_days       = 90
    cognito_sign_in          = true
  }
}

module "stage" {
  source                       = "../../modules/stage"
  environment                  = local.stage.environment
  vpc_cidr                     = local.stage.vpc_cidr
  workspace_name               = local.stage.workspace_name
  nat_gateway                  = local.stage.nat_gateway
  app_count                    = local.stage.app_count
  app_max_count                = local.stage.app_max_count
  app_cpu                      = local.stage.app_cpu
  app_memory                   = local.stage.app_memory
  db_instance_class            = local.stage.db_instance_class
  db_multi_az                  = local.stage.db_multi_az
  db_backup_retention_days     = local.stage.db_backup_retention_days
  db_performance_insights      = local.stage.db_performance_insights
  log_retention_days           = local.stage.log_retention_days
  cognito_sign_in              = local.stage.cognito_sign_in
  domain_name                  = var.domain_name
  route53_zone_id              = var.route53_zone_id
  certificate_arn              = var.certificate_arn
  ecr_repository_url           = var.ecr_repository_url
  image_tag                    = var.image_tag
  github_repository            = var.github_repository
  create_github_oidc_provider  = var.create_github_oidc_provider
  alarm_email                  = var.alarm_email
  admin_bootstrap              = var.admin_bootstrap
  admin_bootstrap_username     = var.admin_bootstrap_username
  admin_bootstrap_display_name = var.admin_bootstrap_display_name
  app_paused                   = var.app_paused
  finder_model_id              = var.finder_model_id
  finder_model_arns            = var.finder_model_arns
  finder_monthly_tokens        = var.finder_monthly_tokens
}

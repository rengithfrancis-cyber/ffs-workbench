# beta: the first stage, deployed automatically from every green main build. Sized like the hand-built ffs-pe-eval evaluation
# environment it replaces (docs/DEPLOYMENT.md#replacing-ffs-pe-eval): one task, no NAT gateway, a micro single-zone database and
# the invitation-only Cognito/MFA sign-in in front. Roughly $75–90 a month in us-east-2 before storage, logs and transfer.
locals {
  stage = {
    environment              = "beta"
    vpc_cidr                 = "10.41.0.0/16"
    workspace_name           = "FFS Workbench · beta (evaluation, not qualified)"
    nat_gateway              = false
    app_count                = 1
    app_max_count            = 1
    app_cpu                  = 1024
    app_memory               = 2048
    db_instance_class        = "db.t4g.micro"
    db_multi_az              = false
    db_backup_retention_days = 1
    db_performance_insights  = false
    log_retention_days       = 30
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

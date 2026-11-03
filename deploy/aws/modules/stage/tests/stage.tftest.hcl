# Offline mock applies of the stage module (mocked AWS provider: no credentials, nothing is created in AWS): tests/test_deploy_pipeline.py and
# the CI terraform job run `terraform test` here (0.99.26, EDR-H65).
mock_provider "aws" {
  # The provider validates ARNs even in a mock apply, so ARN-bearing resources get realistic placeholder values.
  mock_resource "aws_sns_topic" {
    defaults = { arn = "arn:aws:sns:us-east-2:123456789012:ffs-test-alarms" }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::123456789012:role/ffs-test" }
  }
  mock_resource "aws_cognito_user_pool" {
    defaults = { arn = "arn:aws:cognito-idp:us-east-2:123456789012:userpool/us-east-2_test" }
  }
  mock_resource "aws_lb" {
    defaults = { arn = "arn:aws:elasticloadbalancing:us-east-2:123456789012:loadbalancer/app/ffs-test/0123456789abcdef", arn_suffix = "app/ffs-test/0123456789abcdef" }
  }
  mock_resource "aws_lb_target_group" {
    defaults = { arn = "arn:aws:elasticloadbalancing:us-east-2:123456789012:targetgroup/ffs-test/0123456789abcdef", arn_suffix = "targetgroup/ffs-test/0123456789abcdef" }
  }
  mock_resource "aws_lb_listener" {
    defaults = { arn = "arn:aws:elasticloadbalancing:us-east-2:123456789012:listener/app/ffs-test/0123456789abcdef/0123456789abcdef" }
  }
  mock_resource "aws_ecs_cluster" {
    defaults = { arn = "arn:aws:ecs:us-east-2:123456789012:cluster/ffs-test", id = "arn:aws:ecs:us-east-2:123456789012:cluster/ffs-test" }
  }
  mock_resource "aws_ecs_task_definition" {
    defaults = { arn = "arn:aws:ecs:us-east-2:123456789012:task-definition/ffs-test:1" }
  }
  mock_resource "aws_db_instance" {
    defaults = {
      address            = "ffs-test.example.us-east-2.rds.amazonaws.com"
      port               = 5432
      master_user_secret = [{ secret_arn = "arn:aws:secretsmanager:us-east-2:123456789012:secret:rds-test", kms_key_id = "", secret_status = "active" }]
    }
  }
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
  override_data {
    target = data.aws_availability_zones.available
    values = { names = ["us-east-2a", "us-east-2b", "us-east-2c"] }
  }
  override_data {
    target = data.aws_caller_identity.current
    values = { account_id = "123456789012" }
  }
  override_data {
    target = data.aws_region.current
    values = { name = "us-east-2" }
  }
}

variables {
  environment                 = "beta"
  vpc_cidr                    = "10.41.0.0/16"
  domain_name                 = "beta.ffs.example.com"
  certificate_arn             = "arn:aws:acm:us-east-2:123456789012:certificate/test"
  ecr_repository_url          = "123456789012.dkr.ecr.us-east-2.amazonaws.com/ffs-workbench"
  image_tag                   = "keep-0123456789ab"
  github_repository           = "owner/repo"
  workspace_name              = "FFS Workbench · beta"
  nat_gateway                 = false
  app_count                   = 1
  app_max_count               = 1
  app_cpu                     = 1024
  app_memory                  = 2048
  db_instance_class           = "db.t4g.micro"
  db_multi_az                 = false
  db_backup_retention_days    = 1
  db_performance_insights     = false
  log_retention_days          = 30
  cognito_sign_in             = true
  create_github_oidc_provider = false
}

run "alpha_shape" {
  command   = apply
  state_key = "alpha"
  variables {
    environment = "alpha"
    vpc_cidr    = "10.43.0.0/16"
    domain_name = "alpha.ffs.example.com"
  }
  assert {
    condition     = length(aws_nat_gateway.main) == 0 && length(aws_eip.nat) == 0
    error_message = "alpha runs without a NAT gateway"
  }
  assert {
    condition     = aws_ecs_service.app.network_configuration[0].assign_public_ip == true
    error_message = "without NAT the tasks need a public address for outbound calls"
  }
  assert {
    condition     = length(aws_cognito_user_pool.main) == 1 && aws_cognito_user_pool.main[0].mfa_configuration == "ON"
    error_message = "alpha has the Cognito sign-in with required MFA"
  }
  assert {
    condition     = aws_cognito_user_pool.main[0].admin_create_user_config[0].allow_admin_create_user_only == true
    error_message = "no self-registration"
  }
  assert {
    condition     = [for a in aws_lb_listener_rule.app.action : a.type] == ["authenticate-cognito", "forward"]
    error_message = "the load balancer authenticates before forwarding"
  }
  assert {
    condition     = jsondecode(aws_ecs_task_definition.app.container_definitions)[0].image == "123456789012.dkr.ecr.us-east-2.amazonaws.com/ffs-workbench:keep-0123456789ab"
    error_message = "the task runs the shared repository's image"
  }
  assert {
    condition     = contains(flatten([for c in data.aws_iam_policy_document.github_assume.statement[0].condition : c.values]), "repo:owner/repo:environment:alpha")
    error_message = "the deploy role trusts only the alpha GitHub environment"
  }
  assert {
    condition     = length(aws_iam_openid_connect_provider.github) == 0
    error_message = "the shared layer owns the OIDC provider in a shared account"
  }
  assert {
    condition     = aws_db_instance.main.multi_az == false && aws_db_instance.main.deletion_protection == true && aws_db_instance.main.publicly_accessible == false
    error_message = "single-zone, protected, private database"
  }
  assert {
    condition     = aws_vpc.main.cidr_block == "10.43.0.0/16"
    error_message = "per-stage address range"
  }
  assert {
    condition     = aws_ecs_service.app.desired_count == 1 && aws_appautoscaling_target.app.min_capacity == 1
    error_message = "an unpaused stage runs its tasks"
  }
  assert {
    condition     = length(aws_iam_role_policy.task_finder_model) == 0 && contains([for e in jsondecode(aws_ecs_task_definition.app.container_definitions)[0].environment : "${e.name}=${e.value}"], "FFS_FINDER_MODEL=")
    error_message = "without a model the finder is search-only and the task has no Bedrock permission"
  }
  assert {
    condition     = output.github_environment_variables.COGNITO_DOMAIN == "${aws_cognito_user_pool_domain.main[0].domain}.auth.us-east-2.amazoncognito.com" && output.github_environment_variables.COGNITO_CLIENT_ID == aws_cognito_user_pool_client.alb[0].id
    error_message = "the pipeline is told the exact Cognito domain and client to expect (R-43)"
  }
}

run "beta_shape" {
  command = apply
  assert {
    condition     = length(aws_nat_gateway.main) == 0 && length(aws_eip.nat) == 0
    error_message = "beta runs without a NAT gateway"
  }
  assert {
    condition     = aws_ecs_service.app.network_configuration[0].assign_public_ip == true
    error_message = "without NAT the tasks need a public address for outbound calls"
  }
  assert {
    condition     = length(aws_cognito_user_pool.main) == 1 && aws_cognito_user_pool.main[0].mfa_configuration == "ON"
    error_message = "beta has the Cognito sign-in with required MFA"
  }
  assert {
    condition     = aws_cognito_user_pool.main[0].admin_create_user_config[0].allow_admin_create_user_only == true
    error_message = "no self-registration"
  }
  assert {
    condition     = [for a in aws_lb_listener_rule.app.action : a.type] == ["authenticate-cognito", "forward"]
    error_message = "the load balancer authenticates before forwarding"
  }
  assert {
    condition     = jsondecode(aws_ecs_task_definition.app.container_definitions)[0].image == "123456789012.dkr.ecr.us-east-2.amazonaws.com/ffs-workbench:keep-0123456789ab"
    error_message = "the task runs the shared repository's image"
  }
  assert {
    condition     = contains(flatten([for c in data.aws_iam_policy_document.github_assume.statement[0].condition : c.values]), "repo:owner/repo:environment:beta")
    error_message = "the deploy role trusts only the beta GitHub environment"
  }
  assert {
    condition     = length(aws_iam_openid_connect_provider.github) == 0
    error_message = "the shared layer owns the OIDC provider in a shared account"
  }
  assert {
    condition     = aws_db_instance.main.multi_az == false && aws_db_instance.main.deletion_protection == true && aws_db_instance.main.publicly_accessible == false
    error_message = "single-zone, protected, private database"
  }
  assert {
    condition     = aws_vpc.main.cidr_block == "10.41.0.0/16"
    error_message = "per-stage address range"
  }
  assert {
    condition     = aws_ecs_service.app.desired_count == 1 && aws_appautoscaling_target.app.min_capacity == 1
    error_message = "an unpaused stage runs its tasks"
  }
  assert {
    condition     = length(aws_iam_role_policy.task_finder_model) == 0 && contains([for e in jsondecode(aws_ecs_task_definition.app.container_definitions)[0].environment : "${e.name}=${e.value}"], "FFS_FINDER_MODEL=")
    error_message = "without a model the finder is search-only and the task has no Bedrock permission"
  }
  assert {
    condition     = output.github_environment_variables.COGNITO_DOMAIN == "${aws_cognito_user_pool_domain.main[0].domain}.auth.us-east-2.amazoncognito.com" && output.github_environment_variables.COGNITO_CLIENT_ID == aws_cognito_user_pool_client.alb[0].id
    error_message = "the pipeline is told the exact Cognito domain and client to expect (R-43)"
  }
}

run "finder_model_scoped_to_named_resources" {
  command   = apply
  state_key = "finder"
  variables {
    finder_model_id   = "us.anthropic.test-model"
    finder_model_arns = ["arn:aws:bedrock:us-east-2:123456789012:inference-profile/us.anthropic.test-model", "arn:aws:bedrock:us-east-2::foundation-model/anthropic.test-model"]
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.task_finder_model[0].policy).Statement[0].Action == ["bedrock:InvokeModel"] && length(jsondecode(aws_iam_role_policy.task_finder_model[0].policy).Statement) == 1
    error_message = "the task may only invoke the model"
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.task_finder_model[0].policy).Statement[0].Resource == ["arn:aws:bedrock:us-east-2:123456789012:inference-profile/us.anthropic.test-model", "arn:aws:bedrock:us-east-2::foundation-model/anthropic.test-model"]
    error_message = "only the named model resources"
  }
  assert {
    condition     = contains([for e in jsondecode(aws_ecs_task_definition.app.container_definitions)[0].environment : "${e.name}=${e.value}"], "FFS_FINDER_MODEL=us.anthropic.test-model")
    error_message = "the application is told which model to use"
  }
}

run "finder_model_needs_exact_resources" {
  command = plan
  variables {
    finder_model_id   = "us.anthropic.test-model"
    finder_model_arns = ["arn:aws:bedrock:us-east-2::foundation-model/*"]
  }
  expect_failures = [var.finder_model_arns]
}

run "finder_model_refuses_single_character_wildcard" {
  command = plan
  variables {
    finder_model_id   = "us.anthropic.test-model"
    finder_model_arns = ["arn:aws:bedrock:us-east-2::foundation-model/anthropic.test-model-v?"] # IAM reads ? as a wildcard (R-49)
  }
  expect_failures = [var.finder_model_arns]
}

run "unprotected_image_refused" {
  command = plan
  variables {
    image_tag = "sha-0123456789ab" # a build tag the pipeline's cleanup may delete (R-42)
  }
  expect_failures = [var.image_tag]
}

run "paused_restore_target" {
  command   = apply
  state_key = "paused" # a stage created paused, as the restore target is
  variables {
    app_paused = true
  }
  assert {
    condition     = aws_ecs_service.app.desired_count == 0 && aws_appautoscaling_target.app.min_capacity == 0 && aws_appautoscaling_target.app.max_capacity == 0
    error_message = "a paused stage runs no task and scaling cannot start one (R-44)"
  }
}

run "prod_shape" {
  command = apply
  variables {
    environment              = "prod"
    vpc_cidr                 = "10.40.0.0/16"
    domain_name              = "ffs.example.com"
    nat_gateway              = true
    app_count                = 2
    app_max_count            = 4
    db_instance_class        = "db.t4g.small"
    db_multi_az              = true
    db_backup_retention_days = 14
    db_performance_insights  = true
    log_retention_days       = 90
  }
  assert {
    condition     = length(aws_nat_gateway.main) == 1 && aws_ecs_service.app.network_configuration[0].assign_public_ip == false
    error_message = "prod tasks run in private subnets behind NAT"
  }
  assert {
    condition     = aws_db_instance.main.multi_az == true && aws_db_instance.main.backup_retention_period == 14
    error_message = "prod database is multi-zone with 14-day backups"
  }
  assert {
    condition     = contains(flatten([for c in data.aws_iam_policy_document.github_assume.statement[0].condition : c.values]), "repo:owner/repo:environment:prod")
    error_message = "the prod deploy role trusts only the prod GitHub environment"
  }
}

run "no_outer_sign_in" {
  command = apply
  variables {
    cognito_sign_in = false
  }
  assert {
    condition     = length(aws_cognito_user_pool.main) == 0 && [for a in aws_lb_listener_rule.app.action : a.type] == ["forward"]
    error_message = "without cognito_sign_in the rule only forwards"
  }
  assert {
    condition     = output.github_environment_variables.COGNITO_DOMAIN == "" && output.github_environment_variables.COGNITO_CLIENT_ID == ""
    error_message = "no Cognito identity is expected without the outer sign-in"
  }
}

run "unknown_stage_refused" {
  command = plan
  variables {
    environment = "dev"
  }
  expect_failures = [var.environment]
}

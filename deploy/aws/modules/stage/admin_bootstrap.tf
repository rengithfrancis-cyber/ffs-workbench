# 0.97.2 (Codex review R-03): the first administrator's password reaches the one-off create_admin task only as a Secrets Manager
# reference, read by the execution role. It never appears in a task override, the task details, CloudTrail request parameters,
# Terraform state or a shell history. Turn admin_bootstrap on, put a generated value in the secret, run the task once, sign in and
# change the password, then turn admin_bootstrap off again: that deletes the secret (no recovery window) and its permission.

resource "aws_secretsmanager_secret" "admin_bootstrap" {
  count                   = var.admin_bootstrap ? 1 : 0
  name                    = "${local.name}/admin-bootstrap"
  description             = "One-time password for the first FFS Workbench administrator (docs/DEPLOYMENT.md). Delete after first sign-in."
  recovery_window_in_days = 0
}

resource "aws_iam_role_policy" "execution_admin_bootstrap" {
  count = var.admin_bootstrap ? 1 : 0
  name  = "admin-bootstrap-secret"
  role  = aws_iam_role.execution.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = [aws_secretsmanager_secret.admin_bootstrap[0].arn]
  }] })
}

resource "aws_ecs_task_definition" "admin_bootstrap" {
  count                    = var.admin_bootstrap ? 1 : 0
  family                   = "${local.name}-admin-bootstrap"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  container_definitions = jsonencode([{
    name        = "admin-bootstrap"
    image       = "${var.ecr_repository_url}:${var.image_tag}"
    essential   = true
    command     = ["python", "scripts/create_admin.py", "--username", var.admin_bootstrap_username, "--display-name", var.admin_bootstrap_display_name]
    environment = [{ name = "FFS_DATABASE_URL", value = local.database_url }]
    secrets = [
      { name = "FFS_DATABASE_PASSWORD", valueFrom = "${aws_db_instance.main.master_user_secret[0].secret_arn}:password::" },
      { name = "FFS_ADMIN_PASSWORD", valueFrom = aws_secretsmanager_secret.admin_bootstrap[0].arn },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.app.name
        awslogs-region        = data.aws_region.current.name
        awslogs-stream-prefix = "admin-bootstrap"
      }
    }
  }])
}

output "admin_bootstrap" {
  description = "The one-off first-administrator task (docs/DEPLOYMENT.md); null when admin_bootstrap is off."
  value = var.admin_bootstrap ? {
    secret_arn      = aws_secretsmanager_secret.admin_bootstrap[0].arn
    task_definition = aws_ecs_task_definition.admin_bootstrap[0].family
  } : null
}

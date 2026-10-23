data "aws_caller_identity" "current" {}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${local.name}"
  retention_in_days = var.log_retention_days
}

data "aws_iam_policy_document" "ecs_tasks_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "${local.name}-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "execution_secret" {
  name = "database-secret"
  role = aws_iam_role.execution.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = [aws_db_instance.main.master_user_secret[0].secret_arn]
  }] })
}

# The application needs no AWS permissions, except to call the finder's model when the stage names one (0.99.29, EDR-H68).
resource "aws_iam_role" "task" {
  name               = "${local.name}-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume.json
}

# Only Converse on the named model resources (the foundation model, or an inference profile and the models it routes to); no other
# Bedrock operation, no agents, knowledge bases or model management. Without finder_model_id the finder is search-only.
resource "aws_iam_role_policy" "task_finder_model" {
  count = var.finder_model_id == "" ? 0 : 1
  name  = "finder-model"
  role  = aws_iam_role.task.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = ["bedrock:InvokeModel"], Resource = var.finder_model_arns
  }] })
}

resource "aws_ecs_cluster" "main" {
  name = local.name
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

locals {
  database_url = "postgresql://ffs@${aws_db_instance.main.address}:${aws_db_instance.main.port}/ffs?sslmode=require"
}

resource "aws_ecs_task_definition" "app" {
  family                   = local.name
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.app_cpu
  memory                   = var.app_memory
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  container_definitions = jsonencode([{
    name         = "app"
    image        = "${var.ecr_repository_url}:${var.image_tag}"
    essential    = true
    portMappings = [{ containerPort = 8787, protocol = "tcp" }]
    environment = [
      { name = "FFS_DATABASE_URL", value = local.database_url },
      # The load balancer forwards only domain_name, so host checking happens there.
      { name = "FFS_ALLOWED_HOSTS", value = "*" },
      { name = "FFS_COOKIE_SECURE", value = "1" },
      { name = "FFS_WORKSPACE_NAME", value = var.workspace_name },
      { name = "FFS_WORKERS", value = "2" },
      # The finder's model (empty: search-only) and its monthly token cap across every task (backend/finder_model.py).
      { name = "FFS_FINDER_MODEL", value = var.finder_model_id },
      { name = "FFS_FINDER_REGION", value = data.aws_region.current.name },
      { name = "FFS_FINDER_MONTHLY_TOKENS", value = tostring(var.finder_monthly_tokens) },
    ]
    secrets = [{ name = "FFS_DATABASE_PASSWORD", valueFrom = "${aws_db_instance.main.master_user_secret[0].secret_arn}:password::" }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.app.name
        awslogs-region        = data.aws_region.current.name
        awslogs-stream-prefix = "app"
      }
    }
  }])
}

resource "aws_ecs_service" "app" {
  name                               = "app"
  cluster                            = aws_ecs_cluster.main.id
  task_definition                    = aws_ecs_task_definition.app.arn
  desired_count                      = var.app_paused ? 0 : var.app_count
  launch_type                        = "FARGATE"
  health_check_grace_period_seconds  = 60
  enable_execute_command             = false
  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
  network_configuration {
    subnets          = local.task_subnets
    security_groups  = [aws_security_group.app.id]
    assign_public_ip = !var.nat_gateway
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.app.arn
    container_name   = "app"
    container_port   = 8787
  }
  # The deploy pipeline (.github/workflows/deploy.yml) registers new task definition revisions; Terraform does not roll them back.
  lifecycle {
    ignore_changes = [task_definition, desired_count]
  }
  depends_on = [aws_lb_listener.https]
}

resource "aws_appautoscaling_target" "app" {
  service_namespace  = "ecs"
  resource_id        = "service/${aws_ecs_cluster.main.name}/${aws_ecs_service.app.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  # app_paused holds the service at zero tasks (a restore target, docs/DEPLOYMENT.md#replacing-ffs-pe-eval); scaling cannot start one.
  min_capacity = var.app_paused ? 0 : var.app_count
  max_capacity = var.app_paused ? 0 : var.app_max_count
}

resource "aws_appautoscaling_policy" "cpu" {
  name               = "${local.name}-cpu"
  service_namespace  = aws_appautoscaling_target.app.service_namespace
  resource_id        = aws_appautoscaling_target.app.resource_id
  scalable_dimension = aws_appautoscaling_target.app.scalable_dimension
  policy_type        = "TargetTrackingScaling"
  target_tracking_scaling_policy_configuration {
    target_value = 60
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
  }
}

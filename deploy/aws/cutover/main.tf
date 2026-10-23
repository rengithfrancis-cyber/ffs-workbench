# Two one-off Fargate tasks and a private transfer bucket. The two databases are in different VPCs, so the dump runs next to the
# source and the restore next to the target, exchanging the dump through S3 (no presigned links, no copy on a workstation).
#
# dump:    fingerprint the source, pg_dump (custom format), fingerprint again (they must match: the source is frozen), upload.
# restore: download, check the dump's SHA-256, refuse a target that has any table, pg_restore in ONE transaction stopping at the
#          first error (a failed restore leaves the target empty), then fingerprint the target; it must equal the source's.
# Each task's exit codes and its CloudWatch log (/ffs/cutover) are the record of the copy (docs/DEPLOYMENT.md#replacing-ffs-pe-eval).

locals {
  fingerprint    = file("${path.module}/fingerprint.sql")
  psql           = "psql -X -At -v ON_ERROR_STOP=1 -f <(printf '%s' \"$FINGERPRINT_SQL\")"
  dump_script    = <<-EOT
    set -euo pipefail
    ${local.psql} > /work/source.fingerprint
    pg_dump --format=custom --no-owner --no-privileges --file=/work/workspace.dump
    ${local.psql} > /work/source-after.fingerprint
    cmp /work/source.fingerprint /work/source-after.fingerprint || { echo "The source changed during the dump; freeze it and run again."; exit 1; }
    sha256sum /work/workspace.dump > /work/workspace.dump.sha256
    echo "Source fingerprint:"; cat /work/source.fingerprint; cat /work/workspace.dump.sha256
  EOT
  restore_script = <<-EOT
    set -euo pipefail
    sha256sum -c /work/workspace.dump.sha256
    tables=$(psql -X -At -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog', 'information_schema')")
    [ "$tables" = 0 ] || { echo "The target database already has $tables tables; refusing to restore into it."; exit 1; }
    pg_restore --single-transaction --exit-on-error --no-owner --no-privileges --dbname="$PGDATABASE" /work/workspace.dump
    ${local.psql} > /work/target.fingerprint
    echo "Target fingerprint:"; cat /work/target.fingerprint
    cmp /work/source.fingerprint /work/target.fingerprint || { diff /work/source.fingerprint /work/target.fingerprint || true; echo "Fingerprints differ."; exit 1; }
    echo "Restore complete: every table's row count and SHA-256 equal the source's."
  EOT
  files          = ["workspace.dump", "workspace.dump.sha256", "source.fingerprint"]
  databases = {
    source = var.source_database
    target = var.target_database
  }
}

resource "aws_s3_bucket" "transfer" {
  bucket        = "${var.name}-${data.aws_caller_identity.current.account_id}"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "transfer" {
  bucket                  = aws_s3_bucket.transfer.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "transfer" {
  bucket = aws_s3_bucket.transfer.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "transfer" {
  bucket = aws_s3_bucket.transfer.id
  rule {
    id     = "expire"
    status = "Enabled"
    filter {}
    expiration {
      days = 7
    }
  }
}

resource "aws_s3_bucket_policy" "transfer" {
  bucket = aws_s3_bucket.transfer.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Sid       = "TlsOnly", Effect = "Deny", Principal = "*", Action = "s3:*",
    Resource  = [aws_s3_bucket.transfer.arn, "${aws_s3_bucket.transfer.arn}/*"],
    Condition = { Bool = { "aws:SecureTransport" = "false" } }
  }] })
}

# The task logs are the record of the copy, so destroying this root leaves them in place (skip_destroy).
resource "aws_cloudwatch_log_group" "cutover" {
  name              = "/ffs/cutover"
  retention_in_days = 3653
  skip_destroy      = true
}

data "aws_iam_policy_document" "ecs_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "${var.name}-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "execution_secrets" {
  name = "database-passwords"
  role = aws_iam_role.execution.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = [var.source_database.secret_arn, var.target_database.secret_arn]
  }] })
}

# The dump task may only write the transfer objects, the restore task may only read them.
resource "aws_iam_role" "task" {
  for_each           = toset(["dump", "restore"])
  name               = "${var.name}-${each.key}"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

resource "aws_iam_role_policy" "task" {
  for_each = aws_iam_role.task
  name     = "transfer"
  role     = each.value.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect   = "Allow", Action = each.key == "dump" ? ["s3:PutObject"] : ["s3:GetObject"],
    Resource = [for f in local.files : "${aws_s3_bucket.transfer.arn}/${f}"]
  }] })
}

resource "aws_ecs_task_definition" "copy" {
  for_each                 = { dump = "source", restore = "target" }
  family                   = "${var.name}-${each.key}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 1024
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task[each.key].arn
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }
  volume {
    name = "work"
  }
  container_definitions = jsonencode([
    {
      name        = "postgres"
      image       = var.postgres_image
      essential   = each.key == "restore"
      entryPoint  = ["bash", "-c"]
      command     = [each.key == "dump" ? local.dump_script : local.restore_script]
      mountPoints = [{ sourceVolume = "work", containerPath = "/work" }]
      dependsOn   = each.key == "restore" ? [{ containerName = "s3", condition = "SUCCESS" }] : []
      environment = [
        { name = "PGHOST", value = local.databases[each.value].host },
        { name = "PGPORT", value = tostring(local.databases[each.value].port) },
        { name = "PGDATABASE", value = local.databases[each.value].name },
        { name = "PGUSER", value = local.databases[each.value].username },
        { name = "PGSSLMODE", value = "require" },
        { name = "FINGERPRINT_SQL", value = local.fingerprint },
      ]
      secrets          = [{ name = "PGPASSWORD", valueFrom = "${local.databases[each.value].secret_arn}:password::" }]
      logConfiguration = { logDriver = "awslogs", options = { awslogs-group = aws_cloudwatch_log_group.cutover.name, awslogs-region = var.region, awslogs-stream-prefix = each.key } }
    },
    {
      name             = "s3"
      image            = var.aws_cli_image
      essential        = each.key == "dump"
      entryPoint       = ["bash", "-c"]
      command          = [join(" && ", concat(["set -euo pipefail"], [for f in local.files : each.key == "dump" ? "aws s3 cp /work/${f} s3://${aws_s3_bucket.transfer.bucket}/${f}" : "aws s3 cp s3://${aws_s3_bucket.transfer.bucket}/${f} /work/${f}"]))]
      mountPoints      = [{ sourceVolume = "work", containerPath = "/work" }]
      dependsOn        = each.key == "dump" ? [{ containerName = "postgres", condition = "SUCCESS" }] : []
      logConfiguration = { logDriver = "awslogs", options = { awslogs-group = aws_cloudwatch_log_group.cutover.name, awslogs-region = var.region, awslogs-stream-prefix = each.key } }
    },
  ])
}

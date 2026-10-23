# Offline mock apply of the cutover root (no credentials; nothing is created in AWS): the CI terraform job runs `terraform test`
# here (0.99.28, Codex review R-44).
mock_provider "aws" {
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::123456789012:role/ffs-cutover-test" }
  }
  mock_resource "aws_s3_bucket" {
    defaults = { arn = "arn:aws:s3:::ffs-cutover-123456789012", bucket = "ffs-cutover-123456789012" }
  }
  mock_resource "aws_ecs_task_definition" {
    defaults = { arn = "arn:aws:ecs:us-east-2:123456789012:task-definition/ffs-cutover:1" }
  }
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
  override_data {
    target = data.aws_caller_identity.current
    values = { account_id = "123456789012" }
  }
}

variables {
  region = "us-east-2"
  source_database = {
    host       = "source.example.us-east-2.rds.amazonaws.com", name = "ffs", username = "ffs", cluster = "ffs-pe-eval", assign_public_ip = true,
    secret_arn = "arn:aws:secretsmanager:us-east-2:123456789012:secret:source", subnets = ["subnet-1"], security_group = "sg-source"
  }
  target_database = {
    host       = "target.example.us-east-2.rds.amazonaws.com", name = "ffs", username = "ffs", cluster = "ffs-beta", assign_public_ip = true,
    secret_arn = "arn:aws:secretsmanager:us-east-2:123456789012:secret:target", subnets = ["subnet-2"], security_group = "sg-target"
  }
}

run "copy_tasks" {
  command = apply
  assert {
    condition     = strcontains(jsondecode(aws_ecs_task_definition.copy["restore"].container_definitions)[0].command[0], "pg_restore --single-transaction --exit-on-error")
    error_message = "the restore is one transaction and stops at the first error"
  }
  assert {
    condition     = strcontains(jsondecode(aws_ecs_task_definition.copy["restore"].container_definitions)[0].command[0], "refusing to restore into it")
    error_message = "the restore refuses a target that already has tables"
  }
  assert {
    condition     = strcontains(jsondecode(aws_ecs_task_definition.copy["restore"].container_definitions)[0].command[0], "cmp /work/source.fingerprint /work/target.fingerprint")
    error_message = "the restore task fails unless the target's fingerprint equals the source's"
  }
  assert {
    condition     = strcontains(jsondecode(aws_ecs_task_definition.copy["dump"].container_definitions)[0].command[0], "cmp /work/source.fingerprint /work/source-after.fingerprint")
    error_message = "the dump task fails if the source changed while it was dumped"
  }
  assert {
    condition     = [for c in jsondecode(aws_ecs_task_definition.copy["dump"].container_definitions) : c.essential] == [false, true] && jsondecode(aws_ecs_task_definition.copy["dump"].container_definitions)[1].dependsOn[0].condition == "SUCCESS"
    error_message = "the upload runs only after a successful dump"
  }
  assert {
    condition     = jsondecode(aws_ecs_task_definition.copy["restore"].container_definitions)[0].dependsOn[0] == { containerName = "s3", condition = "SUCCESS" }
    error_message = "the restore runs only after a successful download"
  }
  assert {
    condition     = [for e in jsondecode(aws_ecs_task_definition.copy["restore"].container_definitions)[0].environment : e.value if e.name == "PGHOST"] == ["target.example.us-east-2.rds.amazonaws.com"] && [for e in jsondecode(aws_ecs_task_definition.copy["dump"].container_definitions)[0].environment : e.value if e.name == "PGHOST"] == ["source.example.us-east-2.rds.amazonaws.com"]
    error_message = "the dump reads the source and the restore writes the target"
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.task["dump"].policy).Statement[0].Action == ["s3:PutObject"] && jsondecode(aws_iam_role_policy.task["restore"].policy).Statement[0].Action == ["s3:GetObject"]
    error_message = "the dump can only write and the restore can only read the transfer objects"
  }
  assert {
    condition     = strcontains(output.run["restore"], "--cluster ffs-beta") && strcontains(output.run["dump"], "securityGroups=[sg-source]")
    error_message = "each task runs in its own database's network"
  }
}

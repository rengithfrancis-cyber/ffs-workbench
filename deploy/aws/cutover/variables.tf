variable "region" {
  type = string
}

variable "name" {
  description = "Prefix of the resources, e.g. ffs-cutover-beta."
  type        = string
  default     = "ffs-cutover"
}

variable "source_database" {
  description = <<-EOT
    The workspace being copied (ffs-pe-eval): its database connection (no password: a Secrets Manager secret holding a JSON
    object with a password key, such as an RDS-managed master secret) and the network of a one-off task that can reach it (the
    source application's own subnets and security group, which the database already admits).
  EOT
  type = object({
    host             = string
    port             = optional(number, 5432)
    name             = string
    username         = string
    secret_arn       = string
    cluster          = string
    subnets          = list(string)
    security_group   = string
    assign_public_ip = bool
  })
}

variable "target_database" {
  description = "The destination stage: its database output and migration_task output (deploy/aws/stages/<stage>)."
  type = object({
    host             = string
    port             = optional(number, 5432)
    name             = string
    username         = string
    secret_arn       = string
    cluster          = string
    subnets          = list(string)
    security_group   = string
    assign_public_ip = bool
  })
}

variable "postgres_image" {
  description = "PostgreSQL 16 client tools (pg_dump, pg_restore, psql); the major version matches the servers."
  type        = string
  default     = "public.ecr.aws/docker/library/postgres:16.9-bookworm"
}

variable "aws_cli_image" {
  type    = string
  default = "public.ecr.aws/aws-cli/aws-cli:2.27.50"
}

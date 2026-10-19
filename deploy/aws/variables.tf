variable "region" {
  description = "AWS region, e.g. us-east-1 or eu-west-2."
  type        = string
}

variable "environment" {
  description = "Environment name used in resource names."
  type        = string
  default     = "production"
}

variable "domain_name" {
  description = "Host name users open, e.g. ffs.example.com. The load balancer forwards only this host."
  type        = string
}

variable "route53_zone_id" {
  description = "Route 53 hosted zone for domain_name. When set, the certificate is validated and the DNS record created automatically."
  type        = string
  default     = ""
}

variable "certificate_arn" {
  description = "An issued ACM certificate for domain_name, when DNS is not in Route 53 (leave route53_zone_id empty)."
  type        = string
  default     = ""
}

variable "github_repository" {
  description = "owner/name of the GitHub repository allowed to deploy."
  type        = string
  default     = "rengithfrancis-cyber/ffs-workbench"
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub Actions OIDC provider (set false if the account already has one)."
  type        = bool
  default     = true
}

variable "image_tag" {
  description = "Image tag for the first deployment; later deployments come from CI on version tags."
  type        = string
  default     = "0.93.1"
}

variable "workspace_name" {
  type    = string
  default = "FFS Workbench"
}

variable "app_count" {
  description = "Running application tasks (at least 2 across two zones for availability)."
  type        = number
  default     = 2
}

variable "app_max_count" {
  type    = number
  default = 4
}

variable "app_cpu" {
  description = "Fargate CPU units per task (1024 = 1 vCPU)."
  type        = number
  default     = 1024
}

variable "app_memory" {
  description = "Fargate memory per task in MiB (Chromium for PDFs needs headroom)."
  type        = number
  default     = 2048
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.small"
}

variable "db_allocated_storage" {
  type    = number
  default = 20
}

variable "db_multi_az" {
  description = "Standby database in a second zone (recommended for production; roughly doubles the database cost)."
  type        = bool
  default     = true
}

variable "db_backup_retention_days" {
  type    = number
  default = 14
}

variable "alarm_email" {
  description = "Email for CloudWatch alarms (confirm the subscription email). Empty: no notifications."
  type        = string
  default     = ""
}

variable "admin_bootstrap" {
  description = "Create the one-off first-administrator secret and task (docs/DEPLOYMENT.md). Turn off again after the first sign-in."
  type        = bool
  default     = false
}

variable "admin_bootstrap_username" {
  description = "User name of the first administrator (used only while admin_bootstrap is on)."
  type        = string
  default     = "admin"
}

variable "admin_bootstrap_display_name" {
  description = "Display name of the first administrator (used only while admin_bootstrap is on)."
  type        = string
  default     = "Workspace administrator"
}

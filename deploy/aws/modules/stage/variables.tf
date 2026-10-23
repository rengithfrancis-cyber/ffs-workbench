variable "environment" {
  description = "Stage name (beta, gamma or prod); used in resource names and as the GitHub environment that may deploy here."
  type        = string
  validation {
    condition     = contains(["beta", "gamma", "prod"], var.environment)
    error_message = "environment must be beta, gamma or prod."
  }
}

variable "vpc_cidr" {
  description = "VPC address range; distinct per stage so stages can share an account."
  type        = string
}

variable "domain_name" {
  description = "Host name users open, e.g. beta.ffs.example.com. The load balancer forwards only this host."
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

variable "ecr_repository_url" {
  description = "Shared image repository URL (deploy/aws/shared output ecr_repository_url)."
  type        = string
}

variable "image_tag" {
  description = "Image tag for the first deployment (sha-<12 hex> from the pipeline's image job); later deployments come from the pipeline."
  type        = string
}

variable "github_repository" {
  description = "owner/name of the GitHub repository allowed to deploy."
  type        = string
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub Actions OIDC provider in this account. False when deploy/aws/shared (or another stage) already created it in the same account."
  type        = bool
  default     = false
}

variable "workspace_name" {
  type = string
}

variable "nat_gateway" {
  description = "Run tasks in private subnets behind a NAT gateway (about $35/month). False: tasks run in public subnets with a public address for outbound calls only; inbound traffic is still allowed only from the load balancer."
  type        = bool
}

variable "app_count" {
  description = "Steady-state application tasks."
  type        = number
}

variable "app_max_count" {
  type = number
}

variable "app_paused" {
  description = "Run no application task (minimum and maximum capacity 0) and refuse pipeline deployments, e.g. while a database is restored."
  type        = bool
  default     = false
}

variable "app_cpu" {
  description = "Fargate CPU units per task (1024 = 1 vCPU)."
  type        = number
}

variable "app_memory" {
  description = "Fargate memory per task in MiB (Chromium for PDFs needs headroom)."
  type        = number
}

variable "db_instance_class" {
  type = string
}

variable "db_allocated_storage" {
  type    = number
  default = 20
}

variable "db_multi_az" {
  description = "Standby database in a second zone (roughly doubles the database cost)."
  type        = bool
}

variable "db_backup_retention_days" {
  type = number
}

variable "db_performance_insights" {
  type = bool
}

variable "log_retention_days" {
  type = number
}

variable "cognito_sign_in" {
  description = "Put an invitation-only Cognito sign-in with required TOTP MFA in front of every path (load-balancer authentication). The application's own accounts still apply behind it."
  type        = bool
}

variable "cognito_session_seconds" {
  description = "Load-balancer session length after Cognito sign-in."
  type        = number
  default     = 900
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

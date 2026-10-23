variable "region" {
  description = "AWS region, e.g. us-east-2."
  type        = string
}

variable "domain_name" {
  description = "Host name users open for this stage, e.g. beta.ffs.example.com."
  type        = string
}

variable "route53_zone_id" {
  description = "Route 53 hosted zone for domain_name; empty to supply certificate_arn and create DNS yourself."
  type        = string
  default     = ""
}

variable "certificate_arn" {
  description = "An issued ACM certificate for domain_name when route53_zone_id is empty."
  type        = string
  default     = ""
}

variable "ecr_repository_url" {
  description = "deploy/aws/shared output ecr_repository_url."
  type        = string
}

variable "image_tag" {
  description = "keep-<12 hex> (protected) tag of an image a hand-started Deploy run built; used for the first deployment only."
  type        = string
}

variable "github_repository" {
  type    = string
  default = "rengithfrancis-cyber/ffs-workbench"
}

variable "create_github_oidc_provider" {
  description = "True only when this stage is alone in its AWS account (deploy/aws/shared creates the provider otherwise)."
  type        = bool
  default     = false
}

variable "alarm_email" {
  type    = string
  default = ""
}

variable "admin_bootstrap" {
  description = "First-administrator task (docs/DEPLOYMENT.md); turn off again after the first sign-in."
  type        = bool
  default     = false
}

variable "admin_bootstrap_username" {
  type    = string
  default = "admin"
}

variable "admin_bootstrap_display_name" {
  type    = string
  default = "Workspace administrator"
}

variable "app_paused" {
  description = "No application task and no pipeline deployment, e.g. while restoring a database (docs/DEPLOYMENT.md#replacing-ffs-pe-eval)."
  type        = bool
  default     = false
}

variable "finder_model_id" {
  description = "Bedrock model or inference profile id for the finder's description reading; empty (the default) keeps it search-only."
  type        = string
  default     = ""
}

variable "finder_model_arns" {
  description = "Exact model / inference-profile ARNs the application may invoke (required with finder_model_id)."
  type        = list(string)
  default     = []
}

variable "finder_monthly_tokens" {
  type    = number
  default = 2000000
}

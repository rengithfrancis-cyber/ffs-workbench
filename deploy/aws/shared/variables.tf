variable "region" {
  description = "AWS region, e.g. us-east-2."
  type        = string
}

variable "github_repository" {
  description = "owner/name of the GitHub repository whose main-branch pipeline may push images."
  type        = string
  default     = "rengithfrancis-cyber/ffs-workbench"
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub Actions OIDC provider (false if this account already has one)."
  type        = bool
  default     = true
}

variable "stage_account_ids" {
  description = "Other AWS accounts whose stages pull images from this repository (empty when every stage is in this account)."
  type        = list(string)
  default     = []
}

variable "image_retention_count" {
  description = "Unprotected images (sha-* only) the pipeline keeps; it deletes older ones. Images a stage may run (keep-*) are never deleted."
  type        = number
  default     = 60
  validation {
    condition     = var.image_retention_count >= 1
    error_message = "Keep at least one image."
  }
}

# Shared by every stage: the image repository, the GitHub Actions OIDC trust and the build role that pushes images. Apply this once,
# before any stage (docs/DEPLOYMENT.md#aws). Its state is separate from the stages' states.
terraform {
  required_version = ">= 1.10" # S3 native state locking (use_lockfile)
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
  }
  # Partial configuration: terraform init -backend-config=backend.hcl (copy backend.hcl.example).
  backend "s3" {}
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Application = "ffs-workbench"
      ManagedBy   = "terraform"
      Environment = "shared"
    }
  }
}

data "aws_caller_identity" "current" {}

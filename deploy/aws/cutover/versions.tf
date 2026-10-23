# Temporary: copies one PostgreSQL workspace into a stage's empty, paused database (docs/DEPLOYMENT.md#replacing-ffs-pe-eval;
# 0.99.28, Codex review R-44). Apply it for the cutover, run the dump task and then the restore task, and destroy it afterwards.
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
      Environment = "cutover"
    }
  }
}

data "aws_caller_identity" "current" {}

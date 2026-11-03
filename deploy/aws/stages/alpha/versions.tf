# A deployment stage root: the stage module with this stage's sizing (main.tf) and its own state. versions.tf, variables.tf and
# outputs.tf are identical in every stage (tests/test_deploy_pipeline.py); only main.tf differs.
terraform {
  required_version = ">= 1.10" # S3 native state locking (use_lockfile)
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
  }
  # Partial configuration: terraform init -backend-config=backend.hcl (copy backend.hcl.example; one state key per stage).
  backend "s3" {}
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Application = "ffs-workbench"
      ManagedBy   = "terraform"
      Environment = local.stage.environment
    }
  }
}

# One deployment stage (beta, gamma or prod) of FFS Workbench: network, database, application service, load balancer, optional
# Cognito sign-in, alarms and the stage's GitHub deploy role. Each root under deploy/aws/stages/ calls this module with its own
# sizing and its own Terraform state; the image repository is shared (deploy/aws/shared).
terraform {
  required_version = ">= 1.10" # S3 native state locking (use_lockfile)
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
  }
}

data "aws_region" "current" {}
